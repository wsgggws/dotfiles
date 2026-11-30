require "json"
require "net/http"
require "uri"
require "yaml"

CONFIG = File.expand_path("~/Library/Application Support/com.follow.clash/config.yaml")
LOG = File.expand_path("~/Library/Logs/flclash-failover.log")
GROUP = "节点选择"
INTERVAL = 120
FLCLASH_START_RETRY = 5
TIMEOUT_MS = 5_000
MAX_LATENCY_MS = 600
REGION_MARGIN_MS = 50
PROBE_CONCURRENCY = 6
TEST_URL = "https://www.gstatic.com/generate_204"
HONG_KONG = /香港|Hong[ _-]*Kong|(?<![A-Za-z])HK(?![A-Za-z])|🇭🇰/i
JAPAN = /日本|东京|東京|大阪|Japan|(?<![A-Za-z])JP(?![A-Za-z])|🇯🇵/i
REGIONS = { "hk" => ["香港", HONG_KONG], "jp" => ["日本", JAPAN] }.freeze

def proxy_path(name)
  "/proxies/#{URI.encode_www_form_component(name).gsub('+', '%20')}"
end

def request(http, secret, verb, path, body = nil)
  message = verb.new(path)
  message["Authorization"] = "Bearer #{secret}"
  if body
    message["Content-Type"] = "application/json"
    message.body = JSON.generate(body)
  end
  http.request(message)
end

def read_proxy(http, secret, path)
  response = request(http, secret, Net::HTTP::Get, path)
  raise "读取节点状态失败，HTTP #{response.code}" unless response.is_a?(Net::HTTPSuccess)

  JSON.parse(response.body)
end

def read_group(http, secret, path)
  group = read_proxy(http, secret, path)
  raise "策略组需要保持手动选择类型" unless group["type"] == "Selector"

  group
end

def measure_delay(http, secret, proxy)
  query = URI.encode_www_form(url: TEST_URL, timeout: TIMEOUT_MS, expected: 204)
  response = request(http, secret, Net::HTTP::Get, "#{proxy_path(proxy)}/delay?#{query}")
  return nil if %w[404 503 504].include?(response.code)
  raise "节点检测接口返回 HTTP #{response.code}" unless response.is_a?(Net::HTTPSuccess)

  delay = JSON.parse(response.body).fetch("delay")
  delay if delay.is_a?(Numeric) && delay.positive?
end

def controller_http(host, port)
  http = Net::HTTP.new(host, port, nil)
  http.open_timeout = 2
  http.read_timeout = 8
  http
end

def candidate_delays(http, secret, nodes)
  queue = Queue.new
  workers = [nodes.length, PROBE_CONCURRENCY].min
  nodes.each { |node| queue << node }
  workers.times { queue << nil }
  workers.times.map do
    Thread.new do
      Thread.current.report_on_exception = false
      client = controller_http(http.address, http.port)
      results = []
      while (node = queue.pop)
        delay = measure_delay(client, secret, node)
        results << [node, delay] if delay
      end
      results
    end
  end.flat_map(&:value)
end

def region_rank(node)
  return 0 if HONG_KONG.match?(node)
  return 1 if JAPAN.match?(node)

  2
end

def select_candidate(delays, current_delay)
  faster = delays.select { |_, delay| !current_delay || delay < current_delay }
  fastest = faster.map(&:last).min
  return unless fastest

  ceiling = fastest + REGION_MARGIN_MS
  ceiling = [ceiling, MAX_LATENCY_MS].min if fastest <= MAX_LATENCY_MS
  faster.select { |_, delay| delay <= ceiling }
        .min_by { |name, delay| [region_rank(name), delay, name] }
end

def delay_label(delay)
  delay ? "#{delay} ms" : "超时"
end

def controller(config)
  binding = config.fetch("external-controller", "")
  host, port = binding.split(":", 2)
  unless host == "127.0.0.1" && port.to_s.match?(/\A\d+\z/) && (1..65535).cover?(port.to_i)
    raise "需要 FlClash 的本机控制器 127.0.0.1"
  end
  secret = config.fetch("secret", "").to_s
  raise "未找到 FlClash 控制器密钥" if secret.empty?

  [controller_http(host, port.to_i), secret]
end

def active_node(http, secret, name = GROUP)
  visited = []
  loop do
    raise "策略组循环引用" if visited.include?(name)

    visited << name
    proxy = read_proxy(http, secret, proxy_path(name))
    selected = proxy["now"]
    return name unless selected.is_a?(String) && !selected.empty?

    name = selected
  end
end

def live_status
  config = YAML.safe_load(File.read(CONFIG), aliases: true)
  http, secret = controller(config)
  concrete_nodes = config.fetch("proxies", []).map { |proxy| proxy.fetch("name") }
  node = active_node(http, secret)
  2.times do
    delay = measure_delay(http, secret, node) if concrete_nodes.include?(node)
    current = active_node(http, secret)
    if current == node
      status = concrete_nodes.include?(node) ? (delay ? delay_label(delay) : "超时") : "未测速"
      return { time: Time.now.strftime("%T"), node: node, status: status }
    end
    node = current
  end
  { node: node, status: "节点刚切换" }
rescue SystemCallError, IOError, Net::OpenTimeout, Net::ReadTimeout, JSON::ParserError, Psych::Exception, KeyError, RuntimeError
  { status: "实时检测失败" }
end

def check(config, apply, refresh: false, region: nil)
  http, secret = controller(config)
  path = proxy_path(GROUP)
  group = read_group(http, secret, path)
  concrete_nodes = config.fetch("proxies", []).map { |proxy| proxy.fetch("name") }
  nodes = group.fetch("all") & concrete_nodes
  nodes.reject! { |node| node.match?(/\A(?:剩余流量|套餐到期|到期时间)[：:]/) }
  selected = group.fetch("now")
  current = selected
  if refresh
    region_name, region_pattern = REGIONS.fetch(region) if region
    nodes.select! { |node| region_pattern.match?(node) } if region_pattern
    measurements = candidate_delays(http, secret, nodes)
    replacement, delay = if region
                           measurements.min_by { |name, latency| [latency, name] }
                         else
                           select_candidate(measurements, nil)
                         end
    return "本轮未找到可用#{region_name}节点" unless replacement
    return "当前节点可用，继续使用 #{current}（#{delay_label(delay)}）" if replacement == current
    latency_change = "（测速 → #{delay_label(delay)}）"
    return "预览结果，建议切到 #{replacement}#{latency_change}" unless apply

    return apply_selection(http, secret, path, current, replacement, latency_change)
  end
  current = active_node(http, secret, selected) unless nodes.include?(selected)
  return "「节点选择」当前没有可测速的代理节点" unless concrete_nodes.include?(current)

  current_delay = measure_delay(http, secret, current)
  if current_delay && current_delay <= MAX_LATENCY_MS
    return "当前节点可用，继续使用 #{current}（#{delay_label(current_delay)}）"
  end
  sleep 2
  retry_delay = measure_delay(http, secret, current)
  if retry_delay && retry_delay <= MAX_LATENCY_MS
    return "当前节点复测可用，继续使用 #{current}（#{delay_label(retry_delay)}）"
  end
  current_delay = retry_delay

  replacement, replacement_delay = select_candidate(candidate_delays(http, secret, nodes - [current]), current_delay)
  return "当前节点 #{current}（#{delay_label(current_delay)}），暂无更快节点" unless replacement
  latency_change = "（#{delay_label(current_delay)} → #{delay_label(replacement_delay)}）"
  return "预览结果，建议切到 #{replacement}#{latency_change}" unless apply

  apply_selection(http, secret, path, current, replacement, latency_change, selected: selected)
end

def apply_selection(http, secret, path, current, replacement, latency_change, selected: current)
  latest = read_group(http, secret, path)
  return "策略组已更新，下轮重新检测" unless latest["now"] == selected && latest["all"].include?(replacement)
  if current != selected && active_node(http, secret, selected) != current
    return "策略组已更新，下轮重新检测"
  end

  response = request(http, secret, Net::HTTP::Put, path, { name: replacement })
  raise "切换失败，HTTP #{response.code}" unless response.is_a?(Net::HTTPSuccess)
  return "切换后策略组再次更新，下轮重新检测" unless read_group(http, secret, path)["now"] == replacement

  "已从 #{current} 切换到 #{replacement}#{latency_change}"
end

def refresh_selection(region = nil)
  config = YAML.safe_load(File.read(CONFIG), aliases: true)
  message = check(config, true, refresh: true, region: region)
  File.open(LOG, "a", 0o600) { |file| file.puts "[#{Time.now.strftime('%F %T')}] #{message}" }
  puts message
rescue SystemCallError, IOError, Net::OpenTimeout, Net::ReadTimeout, JSON::ParserError, Psych::Exception
  puts "测速失败，请确认 FlClash 正在运行"
rescue KeyError, RuntimeError => error
  puts error.message
end

def run_monitor(mode)
  watch = !mode.nil?
  background = mode == "--background"
  was_waiting = false
  $stdout.sync = true

  loop do
    started_at = Process.clock_gettime(Process::CLOCK_MONOTONIC)
    delay = INTERVAL
    waiting = false
    output = $stdout
    begin
      config = YAML.safe_load(File.read(CONFIG), aliases: true)
      message = check(config, watch)
    rescue SystemCallError, IOError, Net::OpenTimeout, Net::ReadTimeout, JSON::ParserError, Psych::Exception => error
      if background && (error.is_a?(Errno::ENOENT) || error.is_a?(Errno::ECONNREFUSED))
        message = "等待 FlClash 启动"
        delay = FLCLASH_START_RETRY
        waiting = true
      else
        message = "暂时无法读取 FlClash 配置或连接控制器（#{error.class}）"
        output = $stderr
      end
    rescue KeyError, RuntimeError => error
      message = error.message
      output = $stderr
    end

    if output == $stderr && !watch
      warn message
      exit 1
    end

    unless waiting && was_waiting
      output.puts "[#{Time.now.strftime('%F %T')}] #{message}"
    end
    was_waiting = waiting

    break unless watch
    elapsed = Process.clock_gettime(Process::CLOCK_MONOTONIC) - started_at
    sleep [delay - elapsed, 0].max
  end
end

if $PROGRAM_NAME == __FILE__
  case ARGV
  when ["--status"]
    puts JSON.generate(live_status)
  when ["--refresh"]
    refresh_selection
  when ["--refresh", "hk"], ["--refresh", "jp"]
    refresh_selection(ARGV.last)
  when [], ["--watch"], ["--background"]
    run_monitor(ARGV.first)
  else
    abort "用法：ruby #{File.basename(__FILE__)} [--watch|--background|--status|--refresh [hk|jp]]"
  end
end
