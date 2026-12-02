"""真实 librime 回归：临时用户目录，比较原方案与专业词扩展方案。"""

import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('vocabulary', ROOT / 'manage_vocabulary.py')
vocabulary = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vocabulary)
APPS = (Path.home() / 'Library/Input Methods/Squirrel.app',
        Path('/Library/Input Methods/Squirrel.app'))
APP = next((app for app in APPS if (app / 'Contents/Frameworks/librime.1.dylib').exists()), None)


@unittest.skipUnless(APP, '需要已安装的 macOS 鼠须管；不自动安装')
class EngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='rime-vocabulary-test-')
        cls.addClassCleanup(cls.temp.cleanup)
        cls.dirs = {name: Path(cls.temp.name) / name for name in ('baseline', 'updated')}
        for name, directory in cls.dirs.items():
            directory.mkdir()
            for path in ROOT.glob('*.yaml'):
                # 基线只使用原始码表和原有个人按键习惯。
                if name == 'baseline' and path.name not in (
                    'wubi86.schema.yaml', 'wubi86.dict.yaml', 'wubi86.custom.yaml',
                    'pinyin_simp.schema.yaml', 'pinyin_simp.dict.yaml',
                    'default.custom.yaml', 'squirrel.custom.yaml',
                ):
                    continue
                shutil.copy2(path, directory / path.name)
            if name == 'baseline':
                path = directory / 'wubi86.custom.yaml'
                text = path.read_text(encoding='utf-8')
                for fragment in (
                    '  translator/dictionary: wubi86_extended\n',
                    '  translator/user_dict: wubi86\n',
                    '  translator/prism: wubi86\n',
                    '  reverse_lookup/dictionary: wubi86_lookup\n',
                    '  reverse_lookup/prism: wubi86_lookup\n',
                    '  engine/filters:\n    - uniquifier\n',
                ):
                    if text.count(fragment) != 1:
                        raise AssertionError('基线配置提取失败：' + fragment)
                    text = text.replace(fragment, '')
                path.write_text(text, encoding='utf-8')
            else:
                shutil.copytree(ROOT / 'cn_dicts', directory / 'cn_dicts')
            subprocess.run([str(APP / 'Contents/MacOS/rime_deployer'), '--build',
                            str(directory), str(APP / 'Contents/SharedSupport'),
                            str(directory / 'build')], check=True, capture_output=True)
        cls.words, _, cls.allowed, _ = vocabulary.load_personal(ROOT)
        cls.rows = list(vocabulary.dictionary_rows(ROOT / 'wubi86_personal.dict.yaml'))

    @classmethod
    def probe(cls, name, cases):
        result = subprocess.run(
            [sys.executable, str(ROOT / 'tests/probe_engine.py'), str(APP), str(cls.dirs[name])],
            input=json.dumps(cases), capture_output=True, text=True, check=True,
        )
        return json.loads(result.stdout)

    def test_original_auto_commit_and_first_candidates_are_preserved(self):
        codes = sorted({row[1][:length] for row in self.rows for length in range(1, 5)})
        before = self.probe('baseline', [list(code) for code in codes])
        after = self.probe('updated', [list(code) for code in codes])
        for code, old, new in zip(codes, before, after):
            affected = {row[0] for row in self.rows if row[1].startswith(code)}
            if affected & self.allowed:
                continue
            with self.subTest(code=code):
                if old['commit']:
                    self.assertEqual(old['commit'], new['commit'])
                elif old['candidates']:
                    self.assertEqual(old['candidates'][0]['text'], new['candidates'][0]['text'])

    def test_all_personal_words_can_be_found_without_duplicate_candidates(self):
        cases = [list('z' + pinyin.replace(' ', '')) for pinyin, _ in self.words.values()]
        results = self.probe('updated', cases)
        for word, result in zip(self.words, results):
            with self.subTest(word=word):
                texts = [candidate['text'] for candidate in result['candidates']]
                self.assertIn(word, texts)
                self.assertEqual(len(texts), len(set(texts)))
                self.assertEqual(result['commit'], '')

    def test_wubi_codes_and_ice_vocabulary(self):
        results = self.probe('updated', [list(code) for code in
                             ('imya', 'znihao', 'zyunyuansheng', 'zdidaima')])
        self.assertEqual(results[0]['commit'], '测试')
        self.assertTrue(any(c['text'] == '你好' and 'wqvb' in c['comment']
                            for c in results[1]['candidates']))
        self.assertTrue(any(c['text'] == '云原生' and 'fdtg' in c['comment']
                            for c in results[2]['candidates']))
        self.assertIn('低代码', [c['text'] for c in results[3]['candidates']])

    def test_all_added_wubi_words_are_reachable(self):
        results = self.probe('updated', [list(row[1]) for row in self.rows])
        for row, result in zip(self.rows, results):
            word, code = row[:2]
            if result['commit'] == word or word in [c['text'] for c in result['candidates']]:
                continue
            # 同码超过一页时仍应能通过翻页选择；不要求新增词占据首选。
            pages = self.probe('updated', [list(code) + ['='] * page for page in range(1, 9)])
            with self.subTest(word=word, code=code):
                self.assertTrue(any(word in [c['text'] for c in page['candidates']]
                                    for page in pages), '新增词无法通过五笔码选择')

    def test_original_key_bindings_and_english(self):
        cases = [list('znihao') + [[0xff0d, 0]],  # Return
                 list('channel') + [[0xff0d, 1]],  # Shift+Return
                 list('channel_'), list('a@')]
        before = self.probe('baseline', cases)
        after = self.probe('updated', cases)
        expected = ['你好', 'channel', 'channel_', '工@']
        self.assertEqual([r['commit'] for r in before], expected)
        self.assertEqual([r['commit'] for r in after], expected)


if __name__ == '__main__':
    unittest.main()
