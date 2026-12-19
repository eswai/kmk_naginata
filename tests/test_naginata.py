import sys
import types
import unittest
from pathlib import Path


def _install_kmk_mocks():
    """CPython 上で naginata.py をテストするための最小限の KMK モックを構築する"""
    kmk_pkg = types.ModuleType("kmk")
    keys_mod = types.ModuleType("kmk.keys")
    modules_mod = types.ModuleType("kmk.modules")
    layers_mod = types.ModuleType("kmk.modules.layers")
    holdtap_mod = types.ModuleType("kmk.modules.holdtap")

    class Key:
        def __init__(self, name):
            self.name = name

        def __repr__(self):
            return f"KC.{self.name}"

        def __eq__(self, other):
            return isinstance(other, Key) and self.name == other.name

        def __hash__(self):
            return hash(self.name)

    class ModifierKey(Key):
        def __call__(self, inner):
            return Key(f"{self.name}({inner.name})")

    class _KC:
        def __init__(self):
            self._keys = {}
            for name in (
                "A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M",
                "N", "O", "P", "Q", "R", "S", "T", "U", "V", "W", "X", "Y", "Z",
                "N0", "N1", "N2", "N3", "N4", "N5", "N6", "N7", "N8", "N9",
                "MINS", "COMM", "DOT", "SLSH", "SPC", "ENT", "BSPC", "DEL", "ESC",
                "LEFT", "RIGHT", "UP", "DOWN", "HOME", "END",
                "LANG1", "LANG2", "INT4", "INT5", "NO",
            ):
                self._keys[name] = Key(name)
            for mod_name in ("LSFT", "RSFT", "LCTL", "RCTL", "LALT", "RALT", "LGUI", "RGUI"):
                self._keys[mod_name] = ModifierKey(mod_name)

        def __getattr__(self, name):
            if name in self._keys:
                return self._keys[name]
            raise AttributeError(name)

    KC = _KC()

    def make_key(names=(), **kwargs):
        key = Key(names[0])
        for n in names:
            KC._keys[n] = key
        return key

    class Module:
        pass

    class Layers(Module):
        def activate_layer(self, keyboard, layer):
            if layer not in keyboard.active_layers:
                keyboard.active_layers.insert(0, layer)

        def deactivate_layer(self, keyboard, layer):
            if layer in keyboard.active_layers:
                keyboard.active_layers.remove(layer)

    class HoldTapKey(Key):
        def __init__(self, tap, hold):
            super().__init__(f"HT({tap.name},{hold.name})")
            self.tap = tap
            self.hold = hold

    keys_mod.KC = KC
    keys_mod.Key = Key
    keys_mod.ModifierKey = ModifierKey
    keys_mod.make_key = make_key

    modules_mod.Module = Module
    layers_mod.Layers = Layers
    holdtap_mod.HoldTapKey = HoldTapKey

    sys.modules["kmk"] = kmk_pkg
    sys.modules["kmk.keys"] = keys_mod
    sys.modules["kmk.modules"] = modules_mod
    sys.modules["kmk.modules.layers"] = layers_mod
    sys.modules["kmk.modules.holdtap"] = holdtap_mod

    return KC, Layers, HoldTapKey


KC, Layers, HoldTapKey = _install_kmk_mocks()

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import naginata as ng  # noqa: E402


class FakeKeyboard:
    def __init__(self):
        self.active_layers = [0]
        self.modules = []
        self._coordkeys_pressed = {}
        self.events = []  # [("press"|"release", key), ...]
        self.pressed_now = set()

    def add_key(self, key):
        self.events.append(("press", key))
        self.pressed_now.add(key)

    def remove_key(self, key):
        self.events.append(("release", key))
        self.pressed_now.discard(key)

    def clear_output(self):
        self.events.clear()


class TestNaginataV18(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.kb = FakeKeyboard()
        self.layers = Layers()
        self.mod = ng.Naginata(
            ng_layer=1,
            os_mode=ng.NG_MAC,
            layers=self.layers,
            min_overlap_ms=50,
            key_delay_ms=2,
            unicode_delay_ms=5,
            idle_reset_ms=5000,
            ticks_fn=lambda: self.now,
        )
        self.kb.modules.extend([self.layers, self.mod])
        self.mod.during_bootup(self.kb)

    def drain(self, max_steps=500):
        """出力キューが空になるまで時計を進めながら before_hid_send を回す"""
        steps = 0
        while self.mod.has_pending_output and steps < max_steps:
            self.mod.before_hid_send(self.kb)
            self.now += 10
            steps += 1
        self.assertFalse(self.mod.has_pending_output, "output queue did not drain")

    def press(self, key, dt=0, coord=0):
        self.now += dt
        if coord is not None:
            self.kb._coordkeys_pressed[coord] = key
        return self.mod.process_key(self.kb, key, True, coord)

    def release(self, key, dt=0, coord=0):
        self.now += dt
        if coord is not None:
            self.kb._coordkeys_pressed.pop(coord, None)
        return self.mod.process_key(self.kb, key, False, coord)

    def tap(self, key, dt=10, coord=0):
        self.press(key, dt=dt, coord=coord)
        self.release(key, dt=dt, coord=coord)
        self.drain()

    def chord(self, keys, hold_ms=60):
        """同時押しを実行して全離鍵し、出力をすべて排出する"""
        for i, k in enumerate(keys):
            self.press(k, dt=5 if i > 0 else 10, coord=i)
        self.now += hold_ms
        self.mod.before_matrix_scan(self.kb)
        for i, k in enumerate(keys):
            self.release(k, dt=5, coord=i)
        self.drain()

    def enable_ng(self):
        self.press(KC.NGON, coord=None)
        self.release(KC.NGON, coord=None)
        self.drain()
        self.kb.clear_output()

    def tapped_keys(self):
        """press/release ペアから押されたキー列を返す (修飾キー単独プレスは除外せずイベント検証も可)"""
        return [k for ev, k in self.kb.events if ev == "press"]

    def out_str(self):
        """出力された ASCII 文字キーを文字列に変換する"""
        rev = {v: k for k, v in ng._CHAR_TO_KC.items()}
        return "".join(rev[k] for ev, k in self.kb.events if ev == "press" and k in rev)

    # --- 基本・辞書テスト ---

    def test_dictionary_entry_count(self):
        self.assertEqual(ng._DIC_LEN, 232)

    def test_on_off_keys_mac_and_win(self):
        self.assertFalse(self.mod.is_naginata)
        self.assertEqual(self.kb.active_layers, [0])

        # Mac でオン -> LANG1
        self.press(KC.NGON, coord=None)
        self.assertFalse(self.mod.is_naginata)
        self.release(KC.NGON, coord=None)
        self.drain()
        self.assertTrue(self.mod.is_naginata)
        self.assertIn(1, self.kb.active_layers)
        self.assertEqual(self.kb.events, [("press", KC.LANG1), ("release", KC.LANG1)])

        # Mac でオフ -> LANG2
        self.kb.clear_output()
        self.press(KC.NGOFF, coord=None)
        self.release(KC.NGOFF, coord=None)
        self.drain()
        self.assertFalse(self.mod.is_naginata)
        self.assertNotIn(1, self.kb.active_layers)
        self.assertEqual(self.kb.events, [("press", KC.LANG2), ("release", KC.LANG2)])

        # Win に切替 -> オンで INT4、オフで INT5
        self.press(KC.NGSW_WIN)
        self.release(KC.NGSW_WIN)
        self.kb.clear_output()
        self.press(KC.NGON, coord=None)
        self.release(KC.NGON, coord=None)
        self.drain()
        self.assertEqual(self.tapped_keys(), [KC.INT4])
        self.kb.clear_output()
        self.press(KC.NGOFF, coord=None)
        self.release(KC.NGOFF, coord=None)
        self.drain()
        self.assertEqual(self.tapped_keys(), [KC.INT5])

    def test_v18_tanda_and_center_shift_changes(self):
        self.enable_ng()

        # v18 の単打 (Q は単打なし)
        self.tap(KC.NGQ)
        self.assertEqual(self.kb.events, [])

        # v18 センターシフト変更点: W=ね, R=め, S=み, B=ぬ
        cases = [
            ((KC.NGSFT, KC.NGW), "ne"),
            ((KC.NGSFT, KC.NGR), "me"),
            ((KC.NGSFT, KC.NGS), "mi"),
            ((KC.NGSFT, KC.NGB), "nu"),
            ((KC.NGSFT2, KC.NGW), "ne"),
        ]
        for keys, expected in cases:
            self.kb.clear_output()
            self.chord(keys)
            self.assertEqual(self.out_str(), expected, f"failed for {keys}")

        # NGSFT 単押しは Space、NGSFT2 単押しは Enter
        self.kb.clear_output()
        self.tap(KC.NGSFT)
        self.assertEqual(self.tapped_keys(), [KC.SPC])

        self.kb.clear_output()
        self.tap(KC.NGSFT2)
        self.assertEqual(self.tapped_keys(), [KC.ENT])

    def test_no_post_shift(self):
        """後置シフト禁止: 文字 -> NGSFT は 単打 + Space"""
        self.enable_ng()
        self.press(KC.NGJ, dt=10, coord=0)
        self.press(KC.NGSFT, dt=10, coord=1)
        self.release(KC.NGJ, dt=10, coord=0)
        self.release(KC.NGSFT, dt=10, coord=1)
        self.drain()
        self.assertEqual(self.out_str(), "a ")

    def test_v18_youon_and_gairai_changes(self):
        self.enable_ng()
        cases = [
            ((KC.NGS, KC.NGH), "mya"),
            ((KC.NGS, KC.NGP), "myu"),
            ((KC.NGS, KC.NGI), "myo"),
            ((KC.NGF, KC.NGL, KC.NGSCLN), "vu"),
            ((KC.NGF, KC.NGL, KC.NGJ), "va"),
            ((KC.NGF, KC.NGL, KC.NGK), "vi"),
            ((KC.NGF, KC.NGL, KC.NGO), "ve"),
            ((KC.NGF, KC.NGL, KC.NGN), "vo"),
            ((KC.NGF, KC.NGL, KC.NGP), "vuxyu"),
            ((KC.NGO, KC.NGR, KC.NGM), "sye"),
            ((KC.NGI, KC.NGR, KC.NGJ), "zyo"),
        ]
        for keys, expected in cases:
            self.kb.clear_output()
            self.chord(keys)
            self.assertEqual(self.out_str(), expected, f"failed for {keys}")

    def test_partial_3key_chord_splits_recursively(self):
        """M+R は 3キー(しぇ)の途中だが単独定義がない -> 離鍵時に な(na) + し(si) に分割"""
        self.enable_ng()
        self.press(KC.NGM, dt=10, coord=0)
        self.press(KC.NGR, dt=10, coord=1)
        self.now += 60
        self.release(KC.NGM, dt=5, coord=0)
        self.release(KC.NGR, dt=5, coord=1)
        self.drain()
        self.assertEqual(self.out_str(), "nasi")

    # --- オーバーラップ処理 (min_overlap_ms) ---

    def test_overlap_short_rollover_splits_into_individual_keys(self):
        """F -> U の重なりが 50ms 未満で F が先に離れたら「か」+ BS に分割"""
        self.enable_ng()
        self.press(KC.NGF, dt=10, coord=0)
        self.press(KC.NGU, dt=20, coord=1)
        self.assertFalse(self.mod.has_pending_output)

        self.release(KC.NGF, dt=30, coord=0)
        self.drain()
        self.assertEqual(self.out_str(), "ka")

        self.kb.clear_output()
        self.release(KC.NGU, dt=20, coord=1)
        self.drain()
        self.assertEqual(self.tapped_keys(), [KC.BSPC])

    def test_overlap_long_hold_commits_chord_on_timer(self):
        """F -> U の重なりが 50ms 以上経過したら before_matrix_scan で「ざ」確定"""
        self.enable_ng()
        self.press(KC.NGF, dt=10, coord=0)
        self.press(KC.NGU, dt=20, coord=1)
        self.assertFalse(self.mod.has_pending_output)

        self.now += 49
        self.mod.before_matrix_scan(self.kb)
        self.assertFalse(self.mod.has_pending_output)

        self.now += 1
        self.mod.before_matrix_scan(self.kb)
        self.drain()
        self.assertEqual(self.out_str(), "za")

    def test_overlap_second_key_released_first_commits_chord(self):
        """F -> U で後押しの U が先に離れたら短い重なりでも同時押し「ざ」確定"""
        self.enable_ng()
        self.press(KC.NGF, dt=10, coord=0)
        self.press(KC.NGU, dt=10, coord=1)
        self.release(KC.NGU, dt=15, coord=1)
        self.drain()
        self.assertEqual(self.out_str(), "za")

    def test_overlap_disabled_when_zero(self):
        self.mod.min_overlap_ms = 0
        self.enable_ng()
        self.press(KC.NGF, dt=10, coord=0)
        self.press(KC.NGU, dt=10, coord=1)
        self.drain()
        self.assertEqual(self.out_str(), "za")

    # --- 連続シフト ---

    def test_renzoku_shift_space(self):
        self.enable_ng()
        self.press(KC.NGSFT, dt=10, coord=0)
        self.press(KC.NGU, dt=10, coord=1)
        self.release(KC.NGU, dt=10, coord=1)
        self.press(KC.NGI, dt=10, coord=2)
        self.release(KC.NGI, dt=10, coord=2)
        self.release(KC.NGSFT, dt=10, coord=0)
        self.drain()
        self.assertEqual(self.out_str(), "sayo")

    def test_renzoku_shift_dakuon(self):
        self.enable_ng()
        self.press(KC.NGJ, dt=10, coord=0)
        self.press(KC.NGF, dt=10, coord=1)
        self.now += 60
        self.mod.before_matrix_scan(self.kb)
        self.release(KC.NGF, dt=5, coord=1)
        self.press(KC.NGR, dt=10, coord=2)
        self.release(KC.NGR, dt=10, coord=2)
        self.release(KC.NGJ, dt=10, coord=0)
        self.drain()
        self.assertEqual(self.out_str(), "gazi")

    def test_renzoku_shift_edit_mode_df(self):
        self.enable_ng()
        self.press(KC.NGD, dt=10, coord=0)
        self.press(KC.NGF, dt=5, coord=1)
        self.press(KC.NGJ, dt=10, coord=2)
        self.release(KC.NGJ, dt=10, coord=2)
        self.press(KC.NGK, dt=10, coord=3)
        self.release(KC.NGK, dt=10, coord=3)
        self.release(KC.NGD, dt=10, coord=0)
        self.release(KC.NGF, dt=10, coord=1)
        self.drain()
        self.assertEqual(
            self.kb.events,
            [
                ("press", KC.UP),
                ("release", KC.UP),
                ("press", KC.LSFT),
                ("press", KC.UP),
                ("release", KC.UP),
                ("release", KC.LSFT),
            ],
        )

    # --- 編集モード & OS別 Unicode 出力 ---

    def test_edit_modes_os_differences(self):
        self.enable_ng()

        # Mac: DF+Y -> LCTL(A)
        self.chord((KC.NGD, KC.NGF, KC.NGY))
        self.assertEqual(self.tapped_keys(), [KC.LCTL(KC.A)])

        # Mac: JK+F -> 「 (U+300C): LALT 押下 -> 3, 0, 0, c -> LALT 離鍵
        self.kb.clear_output()
        self.chord((KC.NGJ, KC.NGK, KC.NGF))
        self.assertEqual(
            self.kb.events,
            [
                ("press", KC.LALT),
                ("press", KC.N3), ("release", KC.N3),
                ("press", KC.N0), ("release", KC.N0),
                ("press", KC.N0), ("release", KC.N0),
                ("press", KC.C), ("release", KC.C),
                ("release", KC.LALT),
            ],
        )

        # Mac: CV+O -> Paste (LGUI 押下 -> V -> LGUI 離鍵)
        self.kb.clear_output()
        self.chord((KC.NGC, KC.NGV, KC.NGO))
        self.assertEqual(
            self.kb.events,
            [
                ("press", KC.LGUI),
                ("press", KC.V), ("release", KC.V),
                ("release", KC.LGUI),
            ],
        )

        # Windows に切替
        self.press(KC.NGSW_WIN)
        self.release(KC.NGSW_WIN)

        self.kb.clear_output()
        self.chord((KC.NGD, KC.NGF, KC.NGY))
        self.assertEqual(self.tapped_keys(), [KC.HOME])

        # Win: JK+F -> WinCompose (RALT+U -> 3,0,0,c -> ENT -> 確定 ENT)
        self.kb.clear_output()
        self.chord((KC.NGJ, KC.NGK, KC.NGF))
        self.assertEqual(
            self.kb.events,
            [
                ("press", KC.RALT),
                ("press", KC.U), ("release", KC.U),
                ("release", KC.RALT),
                ("press", KC.N3), ("release", KC.N3),
                ("press", KC.N0), ("release", KC.N0),
                ("press", KC.N0), ("release", KC.N0),
                ("press", KC.C), ("release", KC.C),
                ("press", KC.ENT), ("release", KC.ENT),
                ("press", KC.ENT), ("release", KC.ENT),
            ],
        )

        # Linux に切替
        self.press(KC.NGSW_LNX)
        self.release(KC.NGSW_LNX)

        # Linux: JK+F -> INT5 -> LCTL+LSFT+U -> 3,0,0,c -> ENT -> INT4
        self.kb.clear_output()
        self.chord((KC.NGJ, KC.NGK, KC.NGF))
        self.assertEqual(
            self.kb.events,
            [
                ("press", KC.INT5), ("release", KC.INT5),
                ("press", KC.LCTL), ("press", KC.LSFT),
                ("press", KC.U), ("release", KC.U),
                ("release", KC.LSFT), ("release", KC.LCTL),
                ("press", KC.N3), ("release", KC.N3),
                ("press", KC.N0), ("release", KC.N0),
                ("press", KC.N0), ("release", KC.N0),
                ("press", KC.C), ("release", KC.C),
                ("press", KC.ENT), ("release", KC.ENT),
                ("press", KC.INT4), ("release", KC.INT4),
            ],
        )

    def test_show_os_key(self):
        self.kb.clear_output()
        self.press(KC.NG_SHOS)
        self.release(KC.NG_SHOS)
        self.drain()
        self.assertEqual(self.out_str(), "mac")

        self.press(KC.NGSW_WIN)
        self.release(KC.NGSW_WIN)
        self.kb.clear_output()
        self.press(KC.NG_SHOS)
        self.release(KC.NG_SHOS)
        self.drain()
        self.assertEqual(self.out_str(), "win")

        self.press(KC.NGSW_LNX)
        self.release(KC.NGSW_LNX)
        self.kb.clear_output()
        self.press(KC.NG_SHOS)
        self.release(KC.NG_SHOS)
        self.drain()
        self.assertEqual(self.out_str(), "linux")

    # --- 修飾キー一時退避 & オンオフ ---

    def test_modifier_temporarily_disables_ng_layer(self):
        self.enable_ng()
        self.assertIn(1, self.kb.active_layers)

        ret = self.press(KC.LGUI, coord=32)
        self.assertEqual(ret, KC.LGUI)
        self.assertNotIn(1, self.kb.active_layers)

        ret = self.release(KC.LGUI, coord=32)
        self.assertEqual(ret, KC.LGUI)
        self.assertIn(1, self.kb.active_layers)

        ht_sft = HoldTapKey(KC.SPC, KC.LSFT)
        self.press(ht_sft, coord=34)
        self.assertNotIn(1, self.kb.active_layers)
        self.release(ht_sft, coord=34)
        self.assertIn(1, self.kb.active_layers)

    def test_dictionary_hj_fg_on_off(self):
        self.enable_ng()
        self.chord((KC.NGF, KC.NGG))
        self.assertFalse(self.mod.is_naginata)
        self.assertNotIn(1, self.kb.active_layers)
        self.assertEqual(self.tapped_keys(), [KC.LANG2])

    # --- 安定性・長時間稼働テスト ---

    def test_repeated_key_output_does_not_overlap(self):
        """'ん' (nn) で N の press -> release -> press -> release が正しく分離して出力される"""
        self.enable_ng()
        self.tap(KC.NGCOMM)
        self.assertEqual(
            self.kb.events,
            [
                ("press", KC.N), ("release", KC.N),
                ("press", KC.N), ("release", KC.N),
            ],
        )
        self.assertEqual(self.kb.pressed_now, set())

    def test_long_run_1000_keystrokes_no_leak_or_stuck_keys(self):
        """1000 打鍵の連続入力でキュー残留や押しっぱなしキーが発生しないこと"""
        self.enable_ng()
        keys = [KC.NGF, KC.NGJ, KC.NGCOMM, KC.NGR, KC.NGE]
        for i in range(1000):
            k = keys[i % len(keys)]
            self.tap(k, dt=5, coord=i % 5)
        self.assertEqual(self.mod._out_q, [])
        self.assertEqual(self.mod._out_head, 0)
        self.assertEqual(self.kb.pressed_now, set())
        self.assertEqual(self.mod._pressed_keys, 0)
        self.assertEqual(self.mod._n_pressed_keys, 0)

    def test_watchdog_recovers_from_lost_release(self):
        """異常により離鍵イベントが欠落しても、アイドル後に自動回復すること"""
        self.enable_ng()
        # 異常ケース: LGUI 押下後、物理的には離されたのに release イベントが来なかった
        self.press(KC.LGUI, dt=10, coord=32)
        self.assertNotIn(1, self.kb.active_layers)
        self.kb._coordkeys_pressed.clear()

        # 5000ms 未満ではまだリセットされない
        self.now += 4999
        self.mod.before_matrix_scan(self.kb)
        self.assertNotIn(1, self.kb.active_layers)

        # 5000ms 経過でウォッチドッグが状態とレイヤーを自動回復
        self.now += 1
        self.mod.before_matrix_scan(self.kb)
        self.assertIn(1, self.kb.active_layers)
        self.assertEqual(self.mod._n_modifier, 0)
        self.assertEqual(self.mod._n_pressed_keys, 0)
        self.assertEqual(self.mod._pressed_keys, 0)

        # 回復後に正常に入力できること
        self.kb.clear_output()
        self.tap(KC.NGF)
        self.assertEqual(self.out_str(), "ka")


if __name__ == "__main__":
    unittest.main()
