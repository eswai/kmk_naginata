# KMK薙刀式 (v18 トップ版)

[KMK Firmware](https://github.com/KMKfw/kmk_firmware) 上で日本語かな入力配列「薙刀式」を動作させるためのモジュール実装です。
最新の QMK薙刀式 v18 トップ版 ([eswai/qmk_userspace/users/naginata_v18](https://github.com/eswai/qmk_userspace/tree/main/users/naginata_v18)) の仕様・アルゴリズムに準拠しています。

## 主な機能

- **薙刀式 v18 トップ版 準拠**: 単打・センターシフト・濁音・半濁音・小書き・拗音・外来音・編集モード (`DF` / `JK` / `CV` / `M,`) の全 232 エントリを収録
- **KMK `Module` アーキテクチャ**: `Naginata(Module)` を `keyboard.modules` に追加するだけで利用可能
- **軽量・高安定設計**: 32bit ビットマスク判定と自前の非ブロッキング出力キューにより、`Macros` / `set_timeout` の動的生成によるヒープ断片化やブロッキング無反応を防止。異常時の自己回復ウォッチドッグとアイドル時定期 GC も搭載
- **オーバーラップ処理 (`min_overlap_ms`)**: 高速なロールオーバー打鍵（例: `F`→`U` の短い重なり）を同時押しに誤爆させず個別打鍵に分割（既定 `50` ms、`0` で無効）
- **連続シフト**: 編集モード (`DF`/`CV`/`JK`/`M,`) や Space・濁音キー (`F`/`V`/`J`/`M`) を押し続けたまま連続入力可能
- **修飾キー一時退避**: `Ctrl` / `Cmd` / `Alt` / `Shift` 押下中は自動でベースレイヤーへ退避し、ショートカット入力を妨げない
- **OS 別設定と Unicode 記号入力**: Windows (WinCompose) / macOS ([Ishizuki](https://github.com/eswai/Ishizuki)) / Linux (IBus) に対応

## 使い方

1. サブモジュール（最新の `KMKfw/kmk_firmware`）を取得します。

```sh
git submodule update --init --recursive
```

（最新の KMK に追従したい場合は `git submodule update --remote kmk_firmware` を実行します。）

2. `kmk_firmware/kmk` フォルダと、ルートの `naginata.py` をキーボードの `CIRCUITPY` ドライブへコピーします。
3. `code.py` で `International` 拡張、`Combos` / `Layers` モジュール、および `Naginata` モジュールを登録します（`Macros` モジュールは不要です）。

```python
from kmk.extensions.international import International
from kmk.keys import KC
from kmk.kmk_keyboard import KMKKeyboard
from kmk.modules.combos import Chord, Combos
from kmk.modules.layers import Layers
from naginata import NG_MAC, Naginata

keyboard = KMKKeyboard()
keyboard.extensions.append(International())

combos = Combos()
layers = Layers()
naginata = Naginata(
    ng_layer=1,         # 薙刀式キーを配置するレイヤー番号
    os_mode=NG_MAC,     # NG_WIN / NG_MAC / NG_LINUX
    layers=layers,
    min_overlap_ms=50,  # オーバーラップ閾値 (ms), 0で無効
)

keyboard.modules.extend([combos, layers, naginata])

# ベースレイヤーの H+J / F+G でオン/オフ
# (薙刀式レイヤー上では Naginata 辞書内の H+J / F+G がタイムアウト遅延なしで動作します)
combos.combos = [
    Chord((KC.H, KC.J), KC.NGON, timeout=100, per_key_timeout=False, fast_reset=True),
    Chord((KC.F, KC.G), KC.NGOFF, timeout=100, per_key_timeout=False, fast_reset=True),
]
```

ボード別の完全なサンプルは以下を参照してください。

- `examples/Raspberry_Pi_Pico/code.py`
- `examples/Seeed_XIAO_nRF52840/code_l.py` / `code_r.py`

## カスタムキー一覧

| キーコード | 役割 |
| --- | --- |
| `KC.NGQ` 〜 `KC.NGSLSH` | 薙刀式の文字キー (30キー) |
| `KC.NGSFT` | 左親指シフト (単押しで Space) |
| `KC.NGSFT2` | 右親指シフト (単押しで Enter) |
| `KC.NGON` / `KC.NGOFF` | 薙刀式オン / オフ |
| `KC.NGSW_WIN` / `KC.NGSW_MAC` / `KC.NGSW_LNX` | 対象 OS を Windows / macOS / Linux に切替 |
| `KC.NG_SHOS` | 現在の対象 OS (`win` / `mac` / `linux`) を出力 |

## 編集モードの Unicode 記号入力について

編集モードの記号（`「` `」` `……` `――` 等）の出力には、`Naginata` モジュール内蔵の Unicode 入力シーケンスを使用します（`Macros` モジュール不要）。

- **macOS**: [Ishizuki](https://github.com/eswai/Ishizuki)（Option + 4桁 Hex）
- **Windows**: [WinCompose](https://github.com/samhocevar/wincompose)（Right Alt + `u` + Hex + Enter）
- **Linux**: IBus（Ctrl + Shift + `u` + Hex + Enter）

## CircuitPython 10 / 11 での注意点

本家 `KMKfw/kmk_firmware` は CircuitPython 9.x 以前を前提としているため、**CircuitPython 10 / 11** でそのまま動かすと起動時に以下のエラーが発生します。

```text
File "kmk/keys.py", line 67, in closure
SyntaxError: * arg after kwarg
```

以下のいずれかで対応してください：

1. **KMK を書き換えずに使う場合**: マイコンの CircuitPython を **9.2.x**（9.x の最終安定版）にする。
2. **CircuitPython 10 / 11 を使う場合**: `CIRCUITPY/kmk/keys.py` の 67 行目を以下のように 1 行修正する。

```python
# 修正前
return make_key(names=names, *args, **kwargs)

# 修正後
return make_key(names, *args, **kwargs)
```

## テスト

PC 上の Python 3 環境で、KMK モックを用いた自動テストを実行できます。

```sh
python3 -m unittest discover -s tests -v
```
