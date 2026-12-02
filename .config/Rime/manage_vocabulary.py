#!/usr/bin/env python3
"""生成个人五笔词库、检查重码；仅 update-ice 显式联网更新固定版本。"""

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
import sys
import urllib.request


ROOT = Path(__file__).resolve().parent
ICE_REPO = 'https://github.com/iDvel/rime-ice'
ICE_FILES = ('cn_dicts/8105.dict.yaml', 'cn_dicts/base.dict.yaml',
             'cn_dicts/ext.dict.yaml', 'licenses/rime-ice-LICENSE')
GENERATED = ('wubi86_personal.dict.yaml', 'wubi86_personal_pinyin.dict.yaml',
             'VOCABULARY_REPORT.md')


def dictionary_rows(path):
    body = path.read_text(encoding='utf-8').split('\n...\n', 1)
    if len(body) != 2:
        raise ValueError(f'{path.name}: 缺少词典头结束标记')
    for line in body[1].splitlines():
        if line and not line.startswith('#'):
            row = line.split('\t')
            if len(row) >= 2:
                yield row


def load_personal(root):
    data = json.loads((root / 'professional.json').read_text(encoding='utf-8'))
    words = {}
    for group, entries in data['groups'].items():
        for word, pinyin in entries.items():
            if word in words:
                raise ValueError(f'重复词语：{word}')
            if len(word) < 2 or not all('\u4e00' <= c <= '\u9fff' for c in word):
                raise ValueError(f'个人词只接受两个及以上基本汉字：{word}')
            if not isinstance(pinyin, str) or not re.fullmatch(r'[a-z]+(?: [a-z]+)+', pinyin):
                raise ValueError(f'请按字填写小写全拼，ü 使用 v：{word}')
            if len(pinyin.split()) != len(word):
                raise ValueError(f'拼音音节数不匹配：{word}')
            words[word] = (pinyin, group)
    overrides = data.get('code_overrides', {})
    allowed = set(data.get('allow_auto_select_changes', []))
    protected = data.get('protected_codes', {})
    if any(not re.fullmatch(r'[a-y]{1,4}', code) for code in protected):
        raise ValueError('受保护编码必须为一至四位五笔码')
    if (set(overrides) | allowed) - words.keys():
        raise ValueError('编码覆盖或上屏例外引用了不存在的个人词')
    for word, code in overrides.items():
        if not re.fullmatch(r'[a-y]{4}', code):
            raise ValueError(f'编码覆盖必须为四位五笔码：{word}')
    return words, overrides, allowed, protected


def full_codes(rows):
    """沿用现有码表；最长单字码优先，同长度取频率最高者。"""
    best = {}
    for row in rows:
        word, code = row[:2]
        if len(word) != 1 or not re.fullmatch(r'[a-y]{2,4}', code):
            continue
        weight = int(row[2]) if len(row) > 2 and row[2].isdigit() else 0
        rank = (len(code), weight)
        if word not in best or rank > best[word][0]:
            best[word] = (rank, code)
    return {word: entry[1] for word, entry in best.items()}


def encode(word, codes):
    chars = [codes[char] for char in word]  # 未知字必须报错，不能猜码。
    if len(chars) == 2:
        return chars[0][:2] + chars[1][:2]
    if len(chars) == 3:
        return chars[0][0] + chars[1][0] + chars[2][:2]
    return chars[0][0] + chars[1][0] + chars[2][0] + chars[-1][0]


def generate(root):
    words, overrides, allowed, protected_codes = load_personal(root)
    rows = list(dictionary_rows(root / 'wubi86.dict.yaml'))
    codes = full_codes(rows)
    existing = {row[0] for row in rows}
    by_code = defaultdict(set)
    for row in rows:
        if re.fullmatch(r'[a-y]{1,4}', row[1]):
            by_code[row[1]].add(row[0])
    # 只需区分 0、1、多个候选；避免每个个人词重复遍历整张码表。
    prefix_matches = defaultdict(set)
    for code, entries in by_code.items():
        for length in range(1, len(code) + 1):
            matches = prefix_matches[code[:length]]
            if len(matches) < 2:
                for word in entries:
                    matches.add(word)
                    if len(matches) == 2:
                        break
    accepted, deferred, present = [], [], []
    for word in words:
        if word in existing:
            present.append(word)
            continue
        try:
            code = overrides[word] if word in overrides else encode(word, codes)
        except KeyError as error:
            raise ValueError(f'{word}：基础码表缺少单字 {error.args[0]}') from error
        protected = []
        for length in range(1, 5):
            prefix = code[:length]
            matches = prefix_matches.get(prefix, set())
            # 包括补全候选；不能把一级简码的单个精确匹配误认为唯一候选。
            if len(matches) == 1 or prefix in protected_codes:
                protected.append(prefix)
        if protected and word not in allowed:
            deferred.append((word, code, ', '.join(protected)))
        else:
            accepted.append((word, code))

    def dictionary(name, entries):
        return ('# 由 manage_vocabulary.py build 生成；请编辑 professional.json。\n'
                '---\nname: ' + name + '\nversion: "1"\nsort: by_weight\n'
                'use_preset_vocabulary: false\n...\n' + ''.join(
                    f'{word}\t{code}\t{weight}\n' for word, code, weight in entries))

    files = {
        GENERATED[0]: dictionary('wubi86_personal', ((w, c, 1) for w, c in accepted)),
        GENERATED[1]: dictionary('wubi86_personal_pinyin',
                                 ((w, p, 1000000) for w, (p, _) in words.items())),
    }
    lines = ['# 个人专业词重码报告', '',
             '由 `manage_vocabulary.py build` 生成；仅统计基础码表，不读取个人学习数据库。', '',
             f'- 个人词：{len(words)}；基础码表已有：{len(present)}。',
             f'- 新增五笔词：{len(accepted)}；为保护原有候选和自动上屏暂缓：{len(deferred)}。',
             '- 所有个人词均加入 z 拼音反查；暂缓词也可用拼音选出。',
             '- 新增五笔词权重为 1；不主动抢占原有静态高频首选。',
             '- 报告不等于实际候选顺序；字符集过滤和本机学习记录会影响结果。', '',
             '## 已接入五笔的词', '', '| 词语 | 编码 | 基础码表同码候选（最多 5 项） |',
             '|---|---|---|']
    for word, code in accepted:
        matches = '、'.join(sorted(by_code[code])[:5]) or '无'
        lines.append(f'| {word} | `{code}` | {matches} |')
    lines += ['', '## 暂缓接入五笔的词', '',
              '下列词仍能使用 z 反查。确认接受自动上屏变化后，将词语加入',
              '`professional.json` 的 `allow_auto_select_changes`，或在',
              '`code_overrides` 指定人工确认的四码，再重新生成和部署。', '',
              '| 词语 | 建议编码 | 受保护的原有候选编码 |', '|---|---|---|']
    lines += [f'| {word} | `{code}` | `{prefix}` |' for word, code, prefix in deferred]
    lines += ['', '## 原生引擎观察到的候选保护', '',
              '| 编码 | 原有行为 |', '|---|---|']
    lines += [f'| `{code}` | {reason} |' for code, reason in protected_codes.items()]
    lines += ['', '## 基础码表已有', '', '、'.join(present) or '无', '']
    files[GENERATED[2]] = '\n'.join(lines)
    return files


def verify_ice(root):
    lock = json.loads((root / 'ice.lock.json').read_text(encoding='utf-8'))
    if lock['repository'] != ICE_REPO or not re.fullmatch(r'[0-9a-f]{40}', lock['revision']):
        raise ValueError('雾凇版本锁定信息无效')
    if set(lock['sha256']) != set(ICE_FILES):
        raise ValueError('雾凇快照文件清单不完整')
    for name, expected in lock['sha256'].items():
        if hashlib.sha256((root / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f'雾凇快照校验失败：{name}')


def update_ice(root, revision):
    if not re.fullmatch(r'[0-9a-f]{40}', revision):
        raise ValueError('--revision 必须为完整的 Git 提交 SHA')
    contents = {}
    for name in ICE_FILES:
        remote = 'LICENSE' if name.startswith('licenses/') else name
        request = urllib.request.Request(
            f'https://raw.githubusercontent.com/iDvel/rime-ice/{revision}/{remote}',
            headers={'User-Agent': 'Rime-personal-vocabulary'})
        with urllib.request.urlopen(request, timeout=60) as response:
            contents[name] = response.read()
        if name.endswith('.yaml') and b'\n...\n' not in contents[name]:
            raise ValueError(f'下载的词典格式异常：{name}')
    # 所有下载均成功才替换文件；日常生成/部署不会联网。
    for name, content in contents.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    lock = {'repository': ICE_REPO, 'revision': revision,
            'sha256': {name: hashlib.sha256(content).hexdigest()
                       for name, content in contents.items()}}
    (root / 'ice.lock.json').write_text(
        json.dumps(lock, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['build', 'check', 'report', 'update-ice'])
    parser.add_argument('query', nargs='?', help='report：按词语或五笔码筛选')
    parser.add_argument('--revision', help='update-ice：指定完整 Git 提交 SHA')
    args = parser.parse_args()
    try:
        if args.command == 'update-ice':
            if not args.revision:
                parser.error('update-ice 需要 --revision；不会自动追随 main')
            update_ice(ROOT, args.revision)
        else:
            verify_ice(ROOT)
            files = generate(ROOT)
            if args.command == 'build':
                for name, content in files.items():
                    path = ROOT / name
                    if not path.exists() or path.read_text(encoding='utf-8') != content:
                        path.write_text(content, encoding='utf-8')
            elif args.command == 'check':
                for name, content in files.items():
                    if not (ROOT / name).exists() or (ROOT / name).read_text(encoding='utf-8') != content:
                        raise ValueError(f'{name} 与源文件不一致，请先执行 build')
            else:
                lines = files['VOCABULARY_REPORT.md'].splitlines()
                print('\n'.join(line for line in lines if not args.query or args.query in line))
    except (ValueError, KeyError, OSError) as error:
        print(str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
