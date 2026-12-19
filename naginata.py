# KMK薙刀式 v18 トップ版 (省メモリ・高安定実装)
# QMK薙刀式 v18 (eswai/qmk_userspace/users/naginata_v18) 準拠

from array import array
import gc

try:
    from micropython import const
except ImportError:
    def const(x):
        return x

from kmk.keys import KC, ModifierKey, make_key
from kmk.modules import Module

try:
    from kmk.modules.layers import Layers
except ImportError:
    Layers = None

try:
    from kmk.modules.holdtap import HoldTapKey
except ImportError:
    HoldTapKey = None

try:
    from supervisor import ticks_ms as _default_ticks_ms
    from kmk.kmktime import ticks_add as _ticks_add
    from kmk.kmktime import ticks_diff as _ticks_diff
except ImportError:
    import time

    def _default_ticks_ms():
        return time.monotonic_ns() // 1_000_000

    def _ticks_diff(new, old):
        return new - old

    def _ticks_add(ticks, delta):
        return ticks + delta


# 対象OS定数
NG_WIN = const(1)
NG_MAC = const(2)
NG_LINUX = const(3)

_NG_MAX_KEYS = const(3)
_OP_PRESS = const(1)
_OP_RELEASE = const(2)
_OP_DELAY = const(3)
_MAX_OUT_QUEUE = const(256)
_GC_INTERVAL = const(200)

# キービット定義
_B_D = const(1 << 12)
_B_F = const(1 << 13)
_B_J = const(1 << 16)
_B_K = const(1 << 17)
_B_C = const(1 << 22)
_B_V = const(1 << 23)
_B_M = const(1 << 26)
_B_COMM = const(1 << 27)
_B_SHFT = const(1 << 30)

# シフト種別テーブル (S_NONE=0, S_SHFT=1, S_DF=2, S_CV=3, S_JK=4, S_MC=5)
_SHIFT_MASKS = (
    0,
    _B_SHFT,
    _B_D | _B_F,
    _B_C | _B_V,
    _B_J | _B_K,
    _B_M | _B_COMM,
)
_SHIFT_LENS = (0, 1, 2, 2, 2, 2)

# アクション定数
_ACT_KANA = const(0)
_ACT_UC = const(1)
_ACT_NG_ON = const(2)
_ACT_NG_OFF = const(3)
_ACT_LEFT = const(4)
_ACT_RIGHT = const(5)
_ACT_UP = const(6)
_ACT_DOWN = const(7)
_ACT_S_LEFT = const(8)
_ACT_S_RIGHT = const(9)
_ACT_S_UP = const(10)
_ACT_S_DOWN = const(11)
_ACT_S_LEFT7 = const(12)
_ACT_S_RIGHT7 = const(13)
_ACT_S_UP7 = const(14)
_ACT_S_DOWN7 = const(15)
_ACT_HOME = const(16)
_ACT_END = const(17)
_ACT_S_HOME = const(18)
_ACT_S_END = const(19)
_ACT_SELECT_LINE = const(20)
_ACT_DEL_TO_END = const(21)
_ACT_ENT_END = const(22)
_ACT_S_ESC3 = const(23)
_ACT_CUT = const(24)
_ACT_COPY = const(25)
_ACT_PASTE = const(26)
_ACT_UNDO = const(27)
_ACT_REDO = const(28)
_ACT_SAVE = const(29)
_ACT_KATAKANA = const(30)
_ACT_HIRAGANA = const(31)
_ACT_SAIHENKAN = const(32)
_ACT_EOF = const(33)
_ACT_ELLIPSIS = const(34)
_ACT_DASH = const(35)
_ACT_MCW = const(36)
_ACT_MCE = const(37)
_ACT_MCR = const(38)
_ACT_MCD = const(39)
_ACT_MCF = const(40)
_ACT_MCG = const(41)
_ACT_MCC = const(42)
_ACT_MCV = const(43)
_ACT_MCB = const(44)
_ACT_BSPC = const(45)
_ACT_DEL = const(46)
_ACT_ENT = const(47)
_ACT_SLSH = const(48)
_ACT_COMM_ENT = const(49)
_ACT_DOT_ENT = const(50)

# 薙刀式 v18 辞書 (232エントリ, CircuitPython の import 時ピーク RAM を抑えるため4分割文字列で格納)
# 書式: "<shift>,<douji_hex>,<action>[,<payload>]"
_DIC_CHUNKS = (
    "0,40000000,0, \n0,2,0,ki\n0,4,0,te\n0,8,0,si\n0,10,4\n0,20,5\n0,40,45\n0,80,0,ru\n0,100,0,su\n0,200,0,he\n0,400,0,ro\n0,800,0,ke\n0,1000,0,to\n0,2000,0,ka\n0,4000,0,xtu\n0,8000,0,ku\n0,10000,0,a\n0,20000,0,i\n0,40000,0,u\n0,80000,0,-\n0,100000,0,ho\n0,200000,0,hi\n0,400000,0,ha\n0,800000,0,ko\n0,1000000,0,so\n0,2000000,0,ta\n0,4000000,0,na\n0,8000000,0,nn\n0,10000000,0,ra\n0,20000000,0,re\n1,2,0,ne\n1,4,0,ri\n1,8,0,me\n1,10,8\n1,20,9\n1,40,0,sa\n1,80,0,yo\n1,100,0,e\n1,200,0,yu\n1,400,0,se\n1,800,0,mi\n1,1000,0,ni\n1,2000,0,ma\n1,4000,0,ti\n1,8000,0,ya\n1,10000,0,no\n1,20000,0,mo\n1,40000,0,tu\n1,80000,0,hu\n1,100000,0,ho\n1,200000,0,hi\n1,400000,0,wo\n1,800000,49\n1,1000000,0,nu\n1,2000000,0,o\n1,4000000,50\n1,8000000,0,mu\n1,10000000,0,wa\n1,20000000,0,re\n0,2040,0,za",
    "0,2100,0,zu\n0,2200,0,be\n0,a000,0,gu\n0,42000,0,du\n0,82000,0,bu\n0,2002000,0,da\n0,10002,0,gi\n0,10004,0,de\n0,10008,0,zi\n0,10400,0,ze\n0,10800,0,ge\n0,11000,0,do\n0,12000,0,ga\n0,14000,0,di\n0,110000,0,bo\n0,210000,0,bi\n0,410000,0,ba\n0,810000,0,go\n0,1010000,0,zo\n0,800200,0,pe\n0,880000,0,pu\n0,4100000,0,po\n0,4200000,0,pi\n0,4400000,0,pa\n0,81,0,xyo\n0,101,0,xe\n0,201,0,xyu\n0,801,0,xke\n0,2001,0,xka\n0,8001,0,xya\n0,10001,0,xa\n0,20001,0,xi\n0,40001,0,xu\n0,2000001,0,xo\n0,10000001,0,xwa\n0,8002,0,kya\n0,8004,0,rya\n0,8008,0,sya\n0,8800,0,mya\n0,9000,0,nya\n0,c000,0,tya\n0,208000,0,hya\n0,202,0,kyu\n0,204,0,ryu\n0,208,0,syu\n0,a00,0,myu\n0,1200,0,nyu\n0,4200,0,tyu\n0,200200,0,hyu\n0,82,0,kyo\n0,84,0,ryo\n0,88,0,syo\n0,880,0,myo\n0,1080,0,nyo\n0,4080,0,tyo\n0,200080,0,hyo\n0,18002,0,gya\n0,18008,0,zya\n0,1c000,0,dya\n0,218000,0,bya",
    "0,10202,0,gyu\n0,10208,0,zyu\n0,14200,0,dyu\n0,210200,0,byu\n0,10082,0,gyo\n0,10088,0,zyo\n0,14080,0,dyo\n0,210080,0,byo\n0,4200080,0,pyo\n0,4200200,0,pyu\n0,4208000,0,pya\n0,4000204,0,texyu\n0,4020004,0,thi\n0,10204,0,dhu\n0,30004,0,dhi\n0,4041000,0,toxu\n0,51000,0,doxu\n0,4000108,0,sye\n0,4004100,0,tye\n0,10108,0,zye\n0,14100,0,dye\n0,880100,0,fe\n0,880200,0,fyu\n0,890000,0,fa\n0,8a0000,0,fi\n0,2880000,0,fo\n0,42100,0,ve\n0,42200,0,vuxyu\n0,52000,0,va\n0,62000,0,vi\n0,c2000,0,vu\n0,2042000,0,vo\n0,840100,0,we\n0,860000,0,wi\n0,2840000,0,uxo\n0,820100,0,ixe\n0,850000,0,tsa\n0,808100,0,kuxe\n0,818000,0,kuxa\n0,828000,0,kuxi\n0,2808000,0,kuxo\n0,10808000,0,kuxwa\n0,a100,0,guxe\n0,1a000,0,guxa\n0,2a000,0,guxi\n0,200a000,0,guxo\n0,1000a000,0,guxwa\n0,18000,2\n1,18000,2\n0,6000,3\n1,6000,3\n0,4800000,47\n1,4800000,47\n2,20,16\n2,40,21\n2,80,32\n2,100,46\n2,200,23\n2,8000,22\n2,10000,6",
    "2,20000,10\n2,40000,14\n2,80000,30\n2,2000000,17\n2,4000000,7\n2,8000000,11\n2,10000000,15\n2,20000000,31\n4,1,33\n4,2,1,／\n4,8,29\n4,10,48\n4,400,34\n4,800,1,『\n4,1000,1,？\n4,2000,1,「\n4,4000,1,（\n4,100000,35\n4,200000,1,』\n4,400000,1,！\n4,800000,1,」\n4,1000000,1,）\n3,20,18\n3,40,24\n3,80,32\n3,100,26\n3,200,27\n3,8000,25\n3,10000,4\n3,20000,5\n3,40000,12\n3,80000,13\n3,2000000,19\n3,4000000,8\n3,8000000,9\n3,10000000,20\n3,20000000,28\n5,1,1,｜\n5,2,36\n5,4,37\n5,8,38\n5,10,1,○\n5,400,1,《\n5,800,1,【\n5,1000,39\n5,2000,40\n5,4000,41\n5,100000,1,》\n5,200000,1,】\n5,400000,42\n5,800000,43\n5,1000000,44",
)


def _load_dic():
    shifts = bytearray()
    doujis = array("I")
    acts = bytearray()
    pidxs = bytearray()
    payloads = []
    pmap = {}
    for chunk in _DIC_CHUNKS:
        for line in chunk.split("\n"):
            parts = line.split(",")
            shifts.append(int(parts[0]))
            doujis.append(int(parts[1], 16))
            acts.append(int(parts[2]))
            if len(parts) > 3:
                p = parts[3]
                idx = pmap.get(p)
                if idx is None:
                    payloads.append(p)
                    idx = len(payloads)
                    pmap[p] = idx
                pidxs.append(idx)
            else:
                pidxs.append(0)
    pmap.clear()
    gc.collect()
    return shifts, doujis, acts, pidxs, tuple(payloads)


_DIC_SHIFTS, _DIC_DOUJIS, _DIC_ACTS, _DIC_PIDXS, _DIC_PAYLOADS = _load_dic()
_DIC_LEN = len(_DIC_SHIFTS)

# カスタムキー登録 (NGQ..NGSLSH = bit 0..29, NGSFT/NGSFT2 = bit 30)
_KEY_TO_BIT = {}
_NG_NAMES = (
    "NGQ", "NGW", "NGE", "NGR", "NGT", "NGY", "NGU", "NGI", "NGO", "NGP",
    "NGA", "NGS", "NGD", "NGF", "NGG", "NGH", "NGJ", "NGK", "NGL", "NGSCLN",
    "NGZ", "NGX", "NGC", "NGV", "NGB", "NGN", "NGM", "NGCOMM", "NGDOT", "NGSLSH",
)
for _i, _name in enumerate(_NG_NAMES):
    _KEY_TO_BIT[make_key(names=(_name,))] = 1 << _i
_KEY_TO_BIT[make_key(names=("NGSFT",))] = _B_SHFT
_KEY_TO_BIT[make_key(names=("NGSFT2",))] = _B_SHFT
del _NG_NAMES

for _name in ("NGON", "NGOFF", "NGSW_WIN", "NGSW_MAC", "NGSW_LNX", "NG_SHOS"):
    make_key(names=(_name,))

# ローマ字 + 16進文字 -> KC 変換テーブル (統合してメモリ節約)
_CHAR_TO_KC = {
    "0": KC.N0, "1": KC.N1, "2": KC.N2, "3": KC.N3, "4": KC.N4,
    "5": KC.N5, "6": KC.N6, "7": KC.N7, "8": KC.N8, "9": KC.N9,
    "a": KC.A, "b": KC.B, "c": KC.C, "d": KC.D, "e": KC.E, "f": KC.F,
    "g": KC.G, "h": KC.H, "i": KC.I, "j": KC.J, "k": KC.K, "l": KC.L,
    "m": KC.M, "n": KC.N, "o": KC.O, "p": KC.P, "q": KC.Q, "r": KC.R,
    "s": KC.S, "t": KC.T, "u": KC.U, "v": KC.V, "w": KC.W, "x": KC.X,
    "y": KC.Y, "z": KC.Z, "-": KC.MINS, ",": KC.COMM, ".": KC.DOT, " ": KC.SPC,
}

# 修飾付きキーの事前キャッシュ
_K_LCTL_A = KC.LCTL(KC.A)
_K_LCTL_E = KC.LCTL(KC.E)
_K_LCTL_C = KC.LCTL(KC.C)
_K_LCTL_I = KC.LCTL(KC.I)
_K_LCTL_J = KC.LCTL(KC.J)
_K_LCTL_K = KC.LCTL(KC.K)
_K_LCTL_S = KC.LCTL(KC.S)
_K_LCTL_U = KC.LCTL(KC.U)
_K_LCTL_V = KC.LCTL(KC.V)
_K_LCTL_X = KC.LCTL(KC.X)
_K_LCTL_Y = KC.LCTL(KC.Y)
_K_LCTL_Z = KC.LCTL(KC.Z)
_K_LCTL_END = KC.LCTL(KC.END)
_K_LGUI_C = KC.LGUI(KC.C)
_K_LGUI_S = KC.LGUI(KC.S)
_K_LGUI_X = KC.LGUI(KC.X)
_K_LGUI_Z = KC.LGUI(KC.Z)
_K_LGUI_DOWN = KC.LGUI(KC.DOWN)
_K_LSFT_LGUI_Z = KC.LSFT(KC.LGUI(KC.Z))
_K_LSFT_HOME = KC.LSFT(KC.HOME)
_K_LSFT_END = KC.LSFT(KC.END)
_K_LSFT_LCTL_A = KC.LSFT(KC.LCTL(KC.A))
_K_LSFT_LCTL_E = KC.LSFT(KC.LCTL(KC.E))

# 連続シフト対象のキー組 (2キーシフト優先)
_RENZOKU_SHIFTS = (
    ((KC.NGD, KC.NGF), _B_D | _B_F),
    ((KC.NGC, KC.NGV), _B_C | _B_V),
    ((KC.NGJ, KC.NGK), _B_J | _B_K),
    ((KC.NGM, KC.NGCOMM), _B_M | _B_COMM),
    ((KC.NGSFT,), _B_SHFT),
    ((KC.NGF,), _B_F),
    ((KC.NGV,), _B_V),
    ((KC.NGJ,), _B_J),
    ((KC.NGM,), _B_M),
)


def _is_modifier_key(key):
    if isinstance(key, ModifierKey):
        return True
    if HoldTapKey is not None and isinstance(key, HoldTapKey):
        hold = getattr(key, "hold", None)
        if isinstance(hold, ModifierKey):
            return True
        meta = getattr(key, "meta", None)
        if meta is not None and isinstance(getattr(meta, "hold", None), ModifierKey):
            return True
    return False


class Naginata(Module):
    """KMK Firmware 用 薙刀式 v18 トップ版モジュール"""

    def __init__(
        self,
        ng_layer=1,
        os_mode=NG_MAC,
        layers=None,
        macros=None,
        min_overlap_ms=50,
        key_delay_ms=2,
        unicode_delay_ms=5,
        idle_reset_ms=5000,
        ticks_fn=None,
    ):
        self.ng_layer = ng_layer
        self.os_mode = os_mode
        self.layers = layers
        self.macros = macros
        self.min_overlap_ms = min_overlap_ms
        self.key_delay_ms = key_delay_ms
        self.unicode_delay_ms = unicode_delay_ms
        self.idle_reset_ms = idle_reset_ms
        self._ticks_ms = ticks_fn if ticks_fn is not None else _default_ticks_ms

        self._keyboard = None
        self._is_naginata = False
        self._n_modifier = 0
        self._n_pressed_keys = 0
        self._pressed_keys = 0
        self._pending = []
        self._last_press_time = 0
        self._last_activity_time = 0
        self._last_pressed_kc = None
        self._defer_flush = False
        self._last_was_renzoku = False

        self._out_q = []
        self._out_head = 0
        self._out_waiting = False
        self._out_wait_until = 0
        self._emit_count = 0

    def during_bootup(self, keyboard):
        self._keyboard = keyboard
        if self.layers is None and Layers is not None:
            for mod in keyboard.modules:
                if isinstance(mod, Layers):
                    self.layers = mod
                    break
        self.switch_os(self.os_mode)

    def before_matrix_scan(self, keyboard):
        self._naginata_task(keyboard)
        self._watchdog_check(keyboard)

    def after_matrix_scan(self, keyboard):
        return

    def before_hid_send(self, keyboard):
        self._pump_output_queue(keyboard)

    def after_hid_send(self, keyboard):
        return

    def on_powersave_enable(self, keyboard):
        return

    def on_powersave_disable(self, keyboard):
        return

    @property
    def is_naginata(self):
        return self._is_naginata

    @property
    def has_pending_output(self):
        return self._out_head < len(self._out_q)

    def naginata_on(self, keyboard=None):
        kb = keyboard or self._keyboard
        self._apply_state(kb, True)
        self._enqueue_tap(
            getattr(KC, "LANG1" if self.os_mode == NG_MAC else "INT4", KC.NO)
        )

    def naginata_off(self, keyboard=None):
        kb = keyboard or self._keyboard
        self._apply_state(kb, False)
        self._enqueue_tap(
            getattr(KC, "LANG2" if self.os_mode == NG_MAC else "INT5", KC.NO)
        )

    def switch_os(self, os_mode):
        if os_mode not in (NG_WIN, NG_MAC, NG_LINUX):
            os_mode = NG_WIN
        self.os_mode = os_mode

    def show_os(self, keyboard=None):
        if self.os_mode == NG_WIN:
            self._enqueue_ascii("win")
        elif self.os_mode == NG_MAC:
            self._enqueue_ascii("mac")
        else:
            self._enqueue_ascii("linux")

    def _layer_is_active(self, keyboard):
        return self.ng_layer in keyboard.active_layers

    def _activate_ng_layer(self, keyboard):
        if self.layers is not None:
            self.layers.activate_layer(keyboard, self.ng_layer)
        elif self.ng_layer not in keyboard.active_layers:
            keyboard.active_layers.insert(0, self.ng_layer)

    def _deactivate_ng_layer(self, keyboard):
        if self.layers is not None:
            self.layers.deactivate_layer(keyboard, self.ng_layer)
        elif self.ng_layer in keyboard.active_layers:
            keyboard.active_layers.remove(self.ng_layer)

    def _clear(self):
        self._pending.clear()
        self._n_modifier = 0
        self._pressed_keys = 0
        self._n_pressed_keys = 0
        self._last_press_time = 0
        self._last_pressed_kc = None
        self._defer_flush = False
        self._last_was_renzoku = False

    def _apply_state(self, keyboard, on):
        self._is_naginata = on
        self._clear()
        if keyboard is None:
            return
        if on:
            self._activate_ng_layer(keyboard)
        else:
            self._deactivate_ng_layer(keyboard)

    def _sync_layer_consistency(self, keyboard):
        active = self._layer_is_active(keyboard)
        if self._n_modifier == 0:
            if self._is_naginata and not active:
                self._activate_ng_layer(keyboard)
            elif not self._is_naginata and active:
                self._deactivate_ng_layer(keyboard)
        elif active:
            self._deactivate_ng_layer(keyboard)

    def _watchdog_check(self, keyboard):
        if self.idle_reset_ms <= 0:
            return
        if (
            self._pressed_keys == 0
            and self._n_pressed_keys == 0
            and self._n_modifier == 0
            and not self._pending
        ):
            return
        if _ticks_diff(self._ticks_ms(), self._last_activity_time) < self.idle_reset_ms:
            return
        if getattr(keyboard, "_coordkeys_pressed", None):
            return
        if self._pending:
            self._flush_pending(keyboard)
        self._clear()
        self._sync_layer_consistency(keyboard)

    def process_key(self, keyboard, key, is_pressed, int_coord):
        self._last_activity_time = self._ticks_ms()

        if int_coord is not None or key in _KEY_TO_BIT:
            if is_pressed:
                self._n_pressed_keys += 1
            elif self._n_pressed_keys > 0:
                self._n_pressed_keys -= 1
            if self._n_pressed_keys == 0:
                self._pressed_keys = 0

        self._sync_layer_consistency(keyboard)

        if key == KC.NGSW_WIN:
            if is_pressed:
                self.switch_os(NG_WIN)
            return None
        if key == KC.NGSW_MAC:
            if is_pressed:
                self.switch_os(NG_MAC)
            return None
        if key == KC.NGSW_LNX:
            if is_pressed:
                self.switch_os(NG_LINUX)
            return None
        if key == KC.NG_SHOS:
            if is_pressed:
                self.show_os(keyboard)
            return None
        if key == KC.NGON:
            if not is_pressed:
                self.naginata_on(keyboard)
            return None
        if key == KC.NGOFF:
            if not is_pressed:
                self.naginata_off(keyboard)
            return None

        if not self._is_naginata:
            return key

        if int_coord is not None and _is_modifier_key(key):
            if is_pressed:
                self._n_modifier += 1
                self._deactivate_ng_layer(keyboard)
            else:
                self._n_modifier -= 1
                if self._n_modifier <= 0:
                    self._n_modifier = 0
                    self._activate_ng_layer(keyboard)
            return key

        bit = _KEY_TO_BIT.get(key)
        if bit is not None:
            if is_pressed:
                self._handle_ng_press(keyboard, key, bit)
            else:
                self._handle_ng_release(keyboard, key, bit)
            return None

        return key

    def _handle_ng_press(self, keyboard, key, bit):
        self._pressed_keys |= bit

        if key == KC.NGSFT or key == KC.NGSFT2:
            self._flush_pending(keyboard)
            self._pending = [key]
        else:
            self._last_pressed_kc = key
            self._last_press_time = self._ticks_ms()

            can_combine = False
            if 0 < len(self._pending) < _NG_MAX_KEYS and self._pending[-1] != key:
                cand = self._pending + [key]
                can_combine = self._count_kana_entries(cand, False) > 0

            if can_combine:
                self._pending.append(key)
            else:
                self._flush_pending(keyboard)
                self._pending = [key]

        renzoku = self._try_renzoku_shift(key)
        self._last_was_renzoku = renzoku

        if self._count_kana_entries(self._pending, False) == 1:
            n_moji = 0
            for k in self._pending:
                if k != KC.NGSFT and k != KC.NGSFT2:
                    n_moji += 1
            if self.min_overlap_ms > 0 and n_moji == 2 and not renzoku:
                self._defer_flush = True
            else:
                self._flush_pending(keyboard)

    def _handle_ng_release(self, keyboard, key, bit):
        if (
            self.min_overlap_ms > 0
            and len(self._pending) == 2
            and not self._last_was_renzoku
            and key != KC.NGSFT
            and key != KC.NGSFT2
            and key != self._last_pressed_kc
            and self._pending[1] == self._last_pressed_kc
            and key in self._pending
            and _ticks_diff(self._ticks_ms(), self._last_press_time)
            < self.min_overlap_ms
        ):
            first = [self._pending[0]]
            self._pending = [self._last_pressed_kc]
            self._defer_flush = False
            self._ng_type(keyboard, first)

        self._pressed_keys &= ~bit

        if self._pressed_keys == 0:
            self._flush_pending(keyboard)
        elif (
            len(self._pending) > 0
            and (not self._defer_flush or key in self._pending)
            and self._count_kana_entries(self._pending, False) == 1
        ):
            self._flush_pending(keyboard)

    def _naginata_task(self, keyboard):
        if (
            self._defer_flush
            and _ticks_diff(self._ticks_ms(), self._last_press_time)
            >= self.min_overlap_ms
        ):
            self._defer_flush = False
            if (
                len(self._pending) > 0
                and self._count_kana_entries(self._pending, False) == 1
            ):
                self._flush_pending(keyboard)

    def _flush_pending(self, keyboard):
        if not self._pending:
            return
        chord = self._pending
        self._pending = []
        self._defer_flush = False
        self._ng_type(keyboard, chord)

    def _try_renzoku_shift(self, key):
        current = 0
        for k in self._pending:
            current |= _KEY_TO_BIT[k]

        for rs_keys, mask in _RENZOKU_SHIFTS:
            if (self._pressed_keys & mask) != mask or (current & mask) == mask:
                continue
            if key in rs_keys or len(rs_keys) + len(self._pending) > _NG_MAX_KEYS:
                continue
            cand = list(rs_keys) + self._pending
            if self._count_kana_entries(cand, True) > 0:
                self._pending = cand
                return True
        return False

    def _count_kana_entries(self, chord, exact_match):
        n = len(chord)
        if n == 0 or n > _NG_MAX_KEYS:
            return 0

        k0 = _KEY_TO_BIT[chord[0]]
        k1 = _KEY_TO_BIT[chord[1]] if n >= 2 else 0
        k2 = _KEY_TO_BIT[chord[2]] if n >= 3 else 0
        all_bits = k0 | k1 | k2

        shifts = _DIC_SHIFTS
        doujis = _DIC_DOUJIS
        count = 0
        for i in range(_DIC_LEN):
            shift = shifts[i]
            douji = doujis[i]
            smask = _SHIFT_MASKS[shift]
            slen = _SHIFT_LENS[shift]
            if slen == 0:
                prefix = 0
                rest = all_bits
            elif slen == 1:
                prefix = k0
                rest = k1 | k2
            else:
                prefix = k0 | k1
                rest = k2

            if exact_match:
                if prefix == smask and rest == douji:
                    count += 1
                    if count > 1:
                        return count
            else:
                if (prefix & ~smask) == 0 and (rest & ~douji) == 0:
                    if all_bits != (smask | douji):
                        return 2
                    count += 1
                    if count > 1:
                        return count
        return count

    def _ng_type(self, keyboard, chord):
        if not chord:
            return
        if len(chord) == 1 and chord[0] == KC.NGSFT2:
            self._enqueue_tap(KC.ENT)
            return

        keyset = 0
        for k in chord:
            keyset |= _KEY_TO_BIT[k]

        shifts = _DIC_SHIFTS
        doujis = _DIC_DOUJIS
        for i in range(_DIC_LEN):
            if (_SHIFT_MASKS[shifts[i]] | doujis[i]) == keyset:
                pidx = _DIC_PIDXS[i]
                payload = _DIC_PAYLOADS[pidx - 1] if pidx else ""
                self._exec_action(keyboard, _DIC_ACTS[i], payload)
                return

        if len(chord) <= 1:
            return
        self._ng_type(keyboard, chord[:-1])
        self._ng_type(keyboard, [chord[-1]])

    # --- 軽量非ブロッキング出力キュー ---

    def _enqueue(self, op, val):
        if len(self._out_q) - self._out_head < _MAX_OUT_QUEUE:
            self._out_q.append((op, val))

    def _enqueue_press(self, key):
        if key != KC.NO:
            self._enqueue(_OP_PRESS, key)

    def _enqueue_release(self, key):
        if key != KC.NO:
            self._enqueue(_OP_RELEASE, key)

    def _enqueue_delay(self, ms):
        if ms > 0:
            self._enqueue(_OP_DELAY, ms)

    def _enqueue_tap(self, key):
        if key != KC.NO:
            self._enqueue(_OP_PRESS, key)
            self._enqueue(_OP_RELEASE, key)

    def _enqueue_repeat(self, key, count):
        if key != KC.NO:
            for _ in range(count):
                self._enqueue(_OP_PRESS, key)
                self._enqueue(_OP_RELEASE, key)

    def _enqueue_shifted(self, key, count=1):
        if key != KC.NO and count > 0:
            self._enqueue(_OP_PRESS, KC.LSFT)
            for _ in range(count):
                self._enqueue(_OP_PRESS, key)
                self._enqueue(_OP_RELEASE, key)
            self._enqueue(_OP_RELEASE, KC.LSFT)

    def _enqueue_os_key(self, win_key, mac_key):
        self._enqueue_tap(mac_key if self.os_mode == NG_MAC else win_key)

    def _enqueue_ascii(self, text):
        for ch in text:
            kc = _CHAR_TO_KC.get(ch)
            if kc is not None:
                self._enqueue_tap(kc)

    def _enqueue_unicode(self, text):
        d = self.unicode_delay_ms
        if self.os_mode == NG_LINUX:
            self._enqueue_tap(getattr(KC, "INT5", KC.NO))
            for ch in text:
                self._enqueue_press(KC.LCTL)
                self._enqueue_press(KC.LSFT)
                self._enqueue_tap(KC.U)
                self._enqueue_release(KC.LSFT)
                self._enqueue_release(KC.LCTL)
                self._enqueue_delay(d)
                self._enqueue_ascii(hex(ord(ch))[2:])
                self._enqueue_tap(KC.ENT)
                self._enqueue_delay(d)
            self._enqueue_tap(getattr(KC, "INT4", KC.NO))
        elif self.os_mode == NG_WIN:
            for ch in text:
                self._enqueue_press(KC.RALT)
                self._enqueue_tap(KC.U)
                self._enqueue_release(KC.RALT)
                self._enqueue_delay(d)
                self._enqueue_ascii(hex(ord(ch))[2:])
                self._enqueue_tap(KC.ENT)
                self._enqueue_delay(d)
            self._enqueue_tap(KC.ENT)
        else:
            for ch in text:
                self._enqueue_press(KC.LALT)
                self._enqueue_delay(d)
                self._enqueue_ascii("%04x" % ord(ch))
                self._enqueue_release(KC.LALT)
                self._enqueue_delay(d)

    def _pump_output_queue(self, keyboard):
        if self._out_head >= len(self._out_q):
            return
        now = self._ticks_ms()
        if self._out_waiting:
            if _ticks_diff(now, self._out_wait_until) < 0:
                return
            self._out_waiting = False

        op, val = self._out_q[self._out_head]
        self._out_head += 1
        if self._out_head >= len(self._out_q):
            self._out_q.clear()
            self._out_head = 0
            self._emit_count += 1
            if self._emit_count >= _GC_INTERVAL:
                self._emit_count = 0
                gc.collect()

        if op == _OP_PRESS:
            keyboard.add_key(val)
            if self.key_delay_ms > 0:
                self._out_wait_until = _ticks_add(now, self.key_delay_ms)
                self._out_waiting = True
        elif op == _OP_RELEASE:
            keyboard.remove_key(val)
            if self.key_delay_ms > 0:
                self._out_wait_until = _ticks_add(now, self.key_delay_ms)
                self._out_waiting = True
        elif op == _OP_DELAY:
            self._out_wait_until = _ticks_add(now, val)
            self._out_waiting = True

    def _home_key(self):
        return _K_LCTL_A if self.os_mode == NG_MAC else KC.HOME

    def _end_key(self):
        return _K_LCTL_E if self.os_mode == NG_MAC else KC.END

    def _s_home_key(self):
        return _K_LSFT_LCTL_A if self.os_mode == NG_MAC else _K_LSFT_HOME

    def _s_end_key(self):
        return _K_LSFT_LCTL_E if self.os_mode == NG_MAC else _K_LSFT_END

    def _exec_action(self, keyboard, action, payload):
        if action == _ACT_KANA:
            self._enqueue_ascii(payload)
        elif action == _ACT_UC:
            self._enqueue_unicode(payload)
        elif action == _ACT_NG_ON:
            self.naginata_on(keyboard)
        elif action == _ACT_NG_OFF:
            self.naginata_off(keyboard)
        elif action == _ACT_BSPC:
            self._enqueue_tap(KC.BSPC)
        elif action == _ACT_DEL:
            self._enqueue_tap(KC.DEL)
        elif action == _ACT_ENT:
            self._enqueue_tap(KC.ENT)
        elif action == _ACT_SLSH:
            self._enqueue_tap(KC.SLSH)
        elif action == _ACT_COMM_ENT:
            self._enqueue_tap(KC.COMM)
            self._enqueue_tap(KC.ENT)
        elif action == _ACT_DOT_ENT:
            self._enqueue_tap(KC.DOT)
            self._enqueue_tap(KC.ENT)
        elif action == _ACT_LEFT:
            self._enqueue_tap(KC.LEFT)
        elif action == _ACT_RIGHT:
            self._enqueue_tap(KC.RIGHT)
        elif action == _ACT_UP:
            self._enqueue_tap(KC.UP)
        elif action == _ACT_DOWN:
            self._enqueue_tap(KC.DOWN)
        elif action == _ACT_S_LEFT:
            self._enqueue_shifted(KC.LEFT, 1)
        elif action == _ACT_S_RIGHT:
            self._enqueue_shifted(KC.RIGHT, 1)
        elif action == _ACT_S_UP:
            self._enqueue_shifted(KC.UP, 1)
        elif action == _ACT_S_DOWN:
            self._enqueue_shifted(KC.DOWN, 1)
        elif action == _ACT_S_LEFT7:
            self._enqueue_shifted(KC.LEFT, 7)
        elif action == _ACT_S_RIGHT7:
            self._enqueue_shifted(KC.RIGHT, 7)
        elif action == _ACT_S_UP7:
            self._enqueue_shifted(KC.UP, 7)
        elif action == _ACT_S_DOWN7:
            self._enqueue_shifted(KC.DOWN, 7)
        elif action == _ACT_HOME:
            self._enqueue_tap(self._home_key())
        elif action == _ACT_END:
            self._enqueue_tap(self._end_key())
        elif action == _ACT_S_HOME:
            self._enqueue_tap(self._s_home_key())
        elif action == _ACT_S_END:
            self._enqueue_tap(self._s_end_key())
        elif action == _ACT_SELECT_LINE:
            self._enqueue_tap(self._end_key())
            self._enqueue_tap(self._s_home_key())
        elif action == _ACT_DEL_TO_END:
            self._enqueue_tap(self._s_end_key())
            self._enqueue_tap(KC.BSPC)
        elif action == _ACT_ENT_END:
            self._enqueue_tap(KC.ENT)
            self._enqueue_tap(self._end_key())
        elif action == _ACT_S_ESC3:
            self._enqueue_shifted(KC.ESC, 3)
        elif action == _ACT_CUT:
            self._enqueue_os_key(_K_LCTL_X, _K_LGUI_X)
        elif action == _ACT_COPY:
            self._enqueue_os_key(_K_LCTL_C, _K_LGUI_C)
        elif action == _ACT_PASTE:
            if self.os_mode == NG_MAC:
                self._enqueue_press(KC.LGUI)
                self._enqueue_delay(100)
                self._enqueue_tap(KC.V)
                self._enqueue_delay(100)
                self._enqueue_release(KC.LGUI)
                self._enqueue_delay(100)
            else:
                self._enqueue_tap(_K_LCTL_V)
        elif action == _ACT_UNDO:
            self._enqueue_os_key(_K_LCTL_Z, _K_LGUI_Z)
        elif action == _ACT_REDO:
            self._enqueue_os_key(_K_LCTL_Y, _K_LSFT_LGUI_Z)
        elif action == _ACT_SAVE:
            self._enqueue_os_key(_K_LCTL_S, _K_LGUI_S)
        elif action == _ACT_KATAKANA:
            self._enqueue_os_key(_K_LCTL_I, _K_LCTL_K)
        elif action == _ACT_HIRAGANA:
            self._enqueue_os_key(_K_LCTL_U, _K_LCTL_J)
        elif action == _ACT_SAIHENKAN:
            if self.os_mode == NG_MAC:
                self._enqueue_repeat(getattr(KC, "LANG1", KC.NO), 2)
            else:
                self._enqueue_tap(getattr(KC, "INT4", KC.NO))
        elif action == _ACT_EOF:
            self._enqueue_os_key(_K_LCTL_END, _K_LGUI_DOWN)
        elif action == _ACT_ELLIPSIS:
            self._enqueue_unicode("……")
        elif action == _ACT_DASH:
            self._enqueue_unicode("――")
        elif action == _ACT_MCW:
            self._enqueue_unicode("　　　×　　　×　　　×")
            self._enqueue_tap(KC.ENT)
        elif action == _ACT_MCE:
            self._enqueue_tap(self._home_key())
            self._enqueue_tap(KC.RIGHT)
            self._enqueue_tap(self._end_key())
            self._enqueue_repeat(KC.DEL, 2)
            self._enqueue_tap(KC.LEFT)
        elif action == _ACT_MCR:
            self._enqueue_tap(self._home_key())
            self._enqueue_tap(KC.ENT)
            self._enqueue_tap(KC.SPC)
            self._enqueue_tap(KC.LEFT)
        elif action == _ACT_MCD:
            self._enqueue_tap(self._home_key())
            self._enqueue_tap(KC.RIGHT)
            self._enqueue_tap(self._end_key())
            self._enqueue_repeat(KC.DEL, 4)
            self._enqueue_tap(KC.LEFT)
        elif action == _ACT_MCF:
            self._enqueue_tap(self._home_key())
            self._enqueue_tap(KC.ENT)
            self._enqueue_repeat(KC.SPC, 3)
            self._enqueue_tap(KC.LEFT)
        elif action == _ACT_MCG:
            self._enqueue_repeat(KC.SPC, 3)
        elif action == _ACT_MCC:
            self._enqueue_unicode("」")
            self._enqueue_tap(KC.ENT)
        elif action == _ACT_MCV:
            self._enqueue_unicode("」")
            self._enqueue_tap(KC.ENT)
            self._enqueue_unicode("「")
        elif action == _ACT_MCB:
            self._enqueue_unicode("」")
            self._enqueue_tap(KC.ENT)
            self._enqueue_tap(KC.SPC)
