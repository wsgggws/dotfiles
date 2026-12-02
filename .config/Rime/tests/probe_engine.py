#!/usr/bin/env python3
"""在独立用户目录中调用鼠须管自带 librime；不读取本机学习词库。"""

import ctypes as C
import json
from pathlib import Path
import sys


class Traits(C.Structure):
    _fields_ = [('data_size', C.c_int)] + [(name, C.c_char_p) for name in (
        'shared_data_dir', 'user_data_dir', 'distribution_name',
        'distribution_code_name', 'distribution_version', 'app_name')]


class Commit(C.Structure):
    _fields_ = [('data_size', C.c_int), ('text', C.c_char_p)]


class Composition(C.Structure):
    _fields_ = [(name, C.c_int) for name in
                ('length', 'cursor_pos', 'sel_start', 'sel_end')] + [('preedit', C.c_char_p)]


class Candidate(C.Structure):
    _fields_ = [('text', C.c_char_p), ('comment', C.c_char_p), ('reserved', C.c_void_p)]


class Menu(C.Structure):
    _fields_ = [(name, C.c_int) for name in ('page_size', 'page_no', 'is_last_page',
                'highlighted_candidate_index', 'num_candidates')] + [
                ('candidates', C.POINTER(Candidate)), ('select_keys', C.c_char_p)]


class Context(C.Structure):
    _fields_ = [('data_size', C.c_int), ('composition', Composition), ('menu', Menu),
                ('commit_text_preview', C.c_char_p), ('select_labels', C.POINTER(C.c_char_p))]


# librime rime_api.h 的稳定 C API 前缀；Bool 使用 rime_get_api 的 int ABI。
API_NAMES = '''setup set_notification_handler initialize finalize start_maintenance
is_maintenance_mode join_maintenance_thread deployer_initialize prebuild deploy
deploy_schema deploy_config_file sync_user_data create_session find_session
destroy_session cleanup_stale_sessions cleanup_all_sessions process_key
commit_composition clear_composition get_commit free_commit get_context
free_context get_status free_status set_option get_option set_property
get_property get_schema_list free_schema_list get_current_schema select_schema'''.split()


class Api(C.Structure):
    _fields_ = [('data_size', C.c_int)] + [(name, C.c_void_p) for name in API_NAMES]


def probe(app, user_dir, cases):
    lib = C.CDLL(str(app / 'Contents/Frameworks/librime.1.dylib'))
    lib.rime_get_api.restype = C.POINTER(Api)
    api = lib.rime_get_api().contents
    if api.data_size < C.sizeof(Api) - C.sizeof(C.c_int):
        raise RuntimeError('librime API 版本不支持此检查')

    def fn(name, restype, *args):
        return C.CFUNCTYPE(restype, *args)(getattr(api, name))

    traits = Traits()
    traits.data_size = C.sizeof(Traits) - C.sizeof(C.c_int)
    traits.shared_data_dir = str(app / 'Contents/SharedSupport').encode()
    traits.user_data_dir = str(user_dir).encode()
    traits.app_name = b'rime.vocabulary-test'
    fn('setup', None, C.POINTER(Traits))(C.byref(traits))
    fn('initialize', None, C.POINTER(Traits))(C.byref(traits))
    create = fn('create_session', C.c_size_t)
    destroy = fn('destroy_session', C.c_int, C.c_size_t)
    select = fn('select_schema', C.c_int, C.c_size_t, C.c_char_p)
    key = fn('process_key', C.c_int, C.c_size_t, C.c_int, C.c_int)
    get_commit = fn('get_commit', C.c_int, C.c_size_t, C.POINTER(Commit))
    free_commit = fn('free_commit', C.c_int, C.POINTER(Commit))
    get_context = fn('get_context', C.c_int, C.c_size_t, C.POINTER(Context))
    free_context = fn('free_context', C.c_int, C.POINTER(Context))

    def decode(s):
        return s.decode() if s else ''

    results = []
    try:
        for case in cases:
            session = create()
            if not session or not select(session, b'wubi86'):
                raise RuntimeError('无法创建五笔测试会话')
            committed = ''
            for event in case:
                code, mask = (ord(event), 0) if isinstance(event, str) else event
                key(session, code, mask)
                commit = Commit()
                commit.data_size = C.sizeof(Commit) - C.sizeof(C.c_int)
                if get_commit(session, C.byref(commit)):
                    committed += decode(commit.text)
                    free_commit(C.byref(commit))
            ctx = Context()
            ctx.data_size = C.sizeof(Context) - C.sizeof(C.c_int)
            if not get_context(session, C.byref(ctx)):
                raise RuntimeError('无法获取五笔测试候选')
            candidates = [{'text': decode(ctx.menu.candidates[i].text),
                           'comment': decode(ctx.menu.candidates[i].comment)}
                          for i in range(ctx.menu.num_candidates)]
            results.append({'commit': committed, 'candidates': candidates,
                            'preedit': decode(ctx.composition.preedit)})
            free_context(C.byref(ctx))
            destroy(session)
    finally:
        fn('finalize', None)()
    return results


if __name__ == '__main__':
    print(json.dumps(probe(Path(sys.argv[1]), Path(sys.argv[2]), json.load(sys.stdin)),
                     ensure_ascii=False))
