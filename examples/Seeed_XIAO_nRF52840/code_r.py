# Seeed XIAO nRF52840 (MABLE Right) KMK薙刀式 v18 サンプル

import gc

import board
from kmk.extensions.international import International
from kmk.hid import HIDModes
from kmk.keys import KC
from kmk.kmk_keyboard import KMKKeyboard
from kmk.modules.combos import Chord, Combos
from kmk.modules.holdtap import HoldTap
from kmk.modules.layers import Layers
from kmk.modules.split import Split, SplitSide, SplitType
from kmk.scanners import DiodeOrientation

from naginata import NG_MAC, Naginata

keyboard = KMKKeyboard()

# 左と逆順
keyboard.col_pins = (board.D1, board.D5, board.D4, board.D8, board.D10)
keyboard.row_pins = (board.D2, board.D3, board.D0, board.D9)
keyboard.diode_orientation = DiodeOrientation.COL2ROW

keyboard.extensions.append(International())

split = Split(split_type=SplitType.BLE, split_side=SplitSide.RIGHT)
keyboard.modules.append(split)

combos = Combos()
keyboard.modules.append(combos)

holdtap = HoldTap()
holdtap.tap_time = 100
keyboard.modules.append(holdtap)

layers = Layers()
keyboard.modules.append(layers)
layers.combo_layers = {
    (2, 3): 4,
}

naginata = Naginata(
    ng_layer=1,
    os_mode=NG_MAC,
    layers=layers,
    min_overlap_ms=50,
)
keyboard.modules.append(naginata)

LOWER = KC.MO(2)
RAISE = KC.MO(3)

combos.combos = [
    Chord((KC.H, KC.J), KC.NGON, timeout=100, per_key_timeout=False, fast_reset=True),
    Chord((KC.F, KC.G), KC.NGOFF, timeout=100, per_key_timeout=False, fast_reset=True),
]

gc.collect()

keyboard.keymap = [
    # Layer 0: QWERTY
    [
        KC.Q     , KC.W     , KC.E     , KC.R     , KC.T     , KC.Y     , KC.U     , KC.I     , KC.O     , KC.P     ,
        KC.A     , KC.S     , KC.D     , KC.F     , KC.G     , KC.H     , KC.J     , KC.K     , KC.L     , KC.SCLN  ,
        KC.Z     , KC.X     , KC.C     , KC.V     , KC.B     , KC.N     , KC.M     , KC.COMM  , KC.DOT   , KC.SLSH  ,
        KC.NO    , KC.LCTL  , LOWER    , KC.SPC   , KC.NO    , KC.NO    , KC.ENT   , RAISE    , KC.RCTL  , KC.NO    ,
    ],
    # Layer 1: 薙刀式 v18
    [
        KC.NGQ   , KC.NGW   , KC.NGE   , KC.NGR   , KC.NGT   , KC.NGY   , KC.NGU   , KC.NGI   , KC.NGO   , KC.NGP   ,
        KC.NGA   , KC.NGS   , KC.NGD   , KC.NGF   , KC.NGG   , KC.NGH   , KC.NGJ   , KC.NGK   , KC.NGL   , KC.NGSCLN,
        KC.NGZ   , KC.NGX   , KC.NGC   , KC.NGV   , KC.NGB   , KC.NGN   , KC.NGM   , KC.NGCOMM, KC.NGDOT , KC.NGSLSH,
        KC.TRNS  , KC.TRNS  , KC.TRNS  , KC.NGSFT , KC.NO    , KC.NO    , KC.NGSFT2, KC.TRNS  , KC.TRNS  , KC.TRNS  ,
    ],
    # Layer 2: LOWER
    [
        KC.TAB   , KC.COLN  , KC.SCLN  , KC.DQT   , KC.QUOT  , KC.SLSH  , KC.N7    , KC.N8    , KC.N9    , KC.MINS  ,
        KC.ESC   , KC.LBRC  , KC.LCBR  , KC.LPRN  , KC.NO    , KC.ASTR  , KC.N4    , KC.N5    , KC.N6    , KC.PLUS  ,
        KC.NO    , KC.RBRC  , KC.RCBR  , KC.RPRN  , KC.NO    , KC.N0    , KC.N1    , KC.N2    , KC.N3    , KC.EQL   ,
        KC.TRNS  , KC.TRNS  , KC.TRNS  , KC.TRNS  , KC.TRNS  , KC.TRNS  , KC.TRNS  , KC.TRNS  , KC.TRNS  , KC.TRNS  ,
    ],
    # Layer 3: RAISE
    [
        KC.TILD  , KC.AT    , KC.HASH  , KC.DLR   , KC.NO    , KC.NO    , KC.HOME  , KC.UP    , KC.END   , KC.DEL   ,
        KC.CIRC  , KC.AMPR  , KC.QUES  , KC.PERC  , KC.INT3  , KC.NO    , KC.LEFT  , KC.DOWN  , KC.RIGHT , KC.BSPC  ,
        KC.GRV   , KC.PIPE  , KC.EXLM  , KC.UNDS  , KC.NO    , KC.NO    , KC.NO    , KC.NO    , KC.NO    , KC.NO    ,
        KC.TRNS  , KC.TRNS  , KC.TRNS  , KC.TRNS  , KC.TRNS  , KC.TRNS  , KC.TRNS  , KC.TRNS  , KC.TRNS  , KC.TRNS  ,
    ],
    # Layer 4: ADJUST
    [
        KC.RESET , KC.BT_CLR, KC.NO    , KC.NO    , KC.NO    , KC.NGSW_WIN, KC.F7  , KC.F8    , KC.F9    , KC.NO    ,
        KC.DEBUG , KC.BT_NXT, KC.NO    , KC.NO    , KC.NO    , KC.NGSW_MAC, KC.F4  , KC.F5    , KC.F6    , KC.NO    ,
        KC.NO    , KC.BT_PRV, KC.NO    , KC.NO    , KC.NO    , KC.NGSW_LNX, KC.F1  , KC.F2    , KC.F3    , KC.NG_SHOS,
        KC.TRNS  , KC.TRNS  , KC.TRNS  , KC.TRNS  , KC.TRNS  , KC.TRNS    , KC.TRNS, KC.TRNS  , KC.TRNS  , KC.TRNS  ,
    ],
]

if __name__ == "__main__":
    keyboard.go(hid_type=HIDModes.BLE, ble_name="MABLE")
