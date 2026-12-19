# Raspberry Pi Pico (Vpico) KMK薙刀式 v18 サンプル

import gc

import board
from kmk.kmk_keyboard import KMKKeyboard
from kmk.keys import KC
from kmk.scanners import DiodeOrientation

gc.collect()
from kmk.extensions.international import International
from kmk.modules.combos import Chord, Combos
from kmk.modules.layers import Layers

gc.collect()
from naginata import NG_MAC, Naginata

gc.collect()

keyboard = KMKKeyboard()

keyboard.col_pins = (
    board.GP15, board.GP14, board.GP13, board.GP12, board.GP11,
    board.GP20, board.GP19, board.GP18, board.GP17, board.GP16,
)
keyboard.row_pins = (board.GP7, board.GP8, board.GP9, board.GP10)
keyboard.diode_orientation = DiodeOrientation.COL2ROW

keyboard.extensions.append(International())

combos = Combos()
keyboard.modules.append(combos)

layers = Layers(combo_layers={
    (2, 3): 4,
})
keyboard.modules.append(layers)

# 薙刀式 v18 モジュール (Combos の後に登録する)
# os_mode: NG_WIN / NG_MAC / NG_LINUX
# min_overlap_ms: 短い重なりを個別打鍵とみなす閾値 (ms)。0 で無効
naginata = Naginata(
    ng_layer=1,
    os_mode=NG_MAC,
    layers=layers,
    min_overlap_ms=50,
)
keyboard.modules.append(naginata)

LOWER = KC.MO(2)
RAISE = KC.MO(3)

# ベースレイヤーでの H+J / F+G 同時押しでオン/オフする
# (薙刀式レイヤー上では Naginata 辞書内の H+J / F+G が遅延なく動作するため、
#  NGH+NGJ / NGF+NGG を Combos に追加する必要はありません)
combos.combos = (
    Chord((KC.H, KC.J), KC.NGON, timeout=100, per_key_timeout=False, fast_reset=True),
    Chord((KC.F, KC.G), KC.NGOFF, timeout=100, per_key_timeout=False, fast_reset=True),
)

keyboard.keymap = (
    # Layer 0: QWERTY
    (
        KC.Q     , KC.W     , KC.E     , KC.R     , KC.T     , KC.Y     , KC.U     , KC.I     , KC.O     , KC.P     ,
        KC.A     , KC.S     , KC.D     , KC.F     , KC.G     , KC.H     , KC.J     , KC.K     , KC.L     , KC.SCLN  ,
        KC.Z     , KC.X     , KC.C     , KC.V     , KC.B     , KC.N     , KC.M     , KC.COMM  , KC.DOT   , KC.SLSH  ,
        KC.LCTL  , KC.LSFT  , KC.LGUI  , LOWER    , KC.SPC   , KC.ENT   , RAISE    , KC.RCTL  , KC.NGON  , KC.NGOFF ,
    ),
    # Layer 1: 薙刀式 v18
    (
        KC.NGQ   , KC.NGW   , KC.NGE   , KC.NGR   , KC.NGT   , KC.NGY   , KC.NGU   , KC.NGI   , KC.NGO   , KC.NGP   ,
        KC.NGA   , KC.NGS   , KC.NGD   , KC.NGF   , KC.NGG   , KC.NGH   , KC.NGJ   , KC.NGK   , KC.NGL   , KC.NGSCLN,
        KC.NGZ   , KC.NGX   , KC.NGC   , KC.NGV   , KC.NGB   , KC.NGN   , KC.NGM   , KC.NGCOMM, KC.NGDOT , KC.NGSLSH,
        KC.LCTL  , KC.LSFT  , KC.LGUI  , LOWER    , KC.NGSFT , KC.NGSFT2, RAISE    , KC.RCTL  , KC.NGON  , KC.NGOFF ,
    ),
    # Layer 2: LOWER (記号・数字)
    (
        KC.TAB   , KC.COLN  , KC.SCLN  , KC.DQT   , KC.QUOT  , KC.SLSH  , KC.N7    , KC.N8    , KC.N9    , KC.MINS  ,
        KC.ESC   , KC.LBRC  , KC.LCBR  , KC.LPRN  , KC.NO    , KC.ASTR  , KC.N4    , KC.N5    , KC.N6    , KC.PLUS  ,
        KC.NO    , KC.RBRC  , KC.RCBR  , KC.RPRN  , KC.NO    , KC.N0    , KC.N1    , KC.N2    , KC.N3    , KC.EQL   ,
        KC.TRNS  , KC.TRNS  , KC.TRNS  , KC.TRNS  , KC.TRNS  , KC.TRNS  , KC.TRNS  , KC.TRNS  , KC.TRNS  , KC.TRNS  ,
    ),
    # Layer 3: RAISE (記号・カーソル)
    (
        KC.TILD  , KC.AT    , KC.HASH  , KC.DLR   , KC.NO    , KC.NO    , KC.HOME  , KC.UP    , KC.END   , KC.DEL   ,
        KC.CIRC  , KC.AMPR  , KC.QUES  , KC.PERC  , KC.INT3  , KC.NO    , KC.LEFT  , KC.DOWN  , KC.RIGHT , KC.BSPC  ,
        KC.GRV   , KC.PIPE  , KC.EXLM  , KC.UNDS  , KC.NO    , KC.NO    , KC.NO    , KC.NO    , KC.NO    , KC.NO    ,
        KC.TRNS  , KC.TRNS  , KC.TRNS  , KC.TRNS  , KC.TRNS  , KC.TRNS  , KC.TRNS  , KC.TRNS  , KC.TRNS  , KC.TRNS  ,
    ),
    # Layer 4: ADJUST (ファンクション・OS切替)
    (
        KC.RESET , KC.F1    , KC.F2    , KC.F3    , KC.F4    , KC.NGSW_WIN, KC.NGSW_MAC, KC.NGSW_LNX, KC.NG_SHOS, KC.NO,
        KC.RELOAD, KC.F5    , KC.F6    , KC.F7    , KC.F8    , KC.NO      , KC.NO      , KC.NO      , KC.NO     , KC.NO,
        KC.NO    , KC.F9    , KC.F10   , KC.F11   , KC.F12   , KC.NO      , KC.NO      , KC.NO      , KC.NO     , KC.NO,
        KC.NO    , KC.NO    , KC.NO    , KC.NO    , KC.NO    , KC.NO      , KC.NO      , KC.NO      , KC.NO     , KC.NO,
    ),
)

if __name__ == "__main__":
    gc.collect()
    keyboard.go()
