# SORAXIOM IPS MAX Logo Tool

FunnyPlaying の後付け液晶 **AGB IPS MAX**（初代ゲームボーイアドバンス用）の起動ロゴを、**Mac から書き込む**ためのツールです。メーカーの書き込みツールは Windows 用なので、Mac 用に作りました。GUI（Tk）と CLI があります。

*English summary: a Mac tool (GUI and CLI) to write custom boot logos to the FunnyPlaying AGB IPS MAX screen for the original Game Boy Advance, over the USB serial port of its USB-C battery module. Unofficial, not affiliated with FunnyPlaying or Nintendo.*

解説記事: https://hack.soraxiom.com/gba-ips-max-custom-logo-from-mac/ （2026年12月21日公開）

## できること

- GBA の USB-C（電池ボックスの USB-C モジュール）を Mac につなぎ、USB シリアル（CH340 系）を検出する
- PNG・JPEG・BMP を 960×80 の黒背景に収め、4 色以下に減色してプレビューする（送信できる大きさに収まるかも確認できる）
- 選んだスロット（1〜10）へロゴを書き込む。書き込み前に画像と書き込み先を確認する画面が出る
- 完全な送信データや送信ログが残っていれば、過去に送ったロゴを PNG に戻す（USB 機器は不要）

今入っているロゴを本体から読み出す方法は見つかっていません。上書きする前に、元の画像を手元に残しておいてください。

## 使い方（GUI）

```sh
python3 -m venv .venv-mac
.venv-mac/bin/python -m pip install -r requirements.txt
PYTHONPATH=src .venv-mac/bin/python tools/ipsmax_app.py
```

Tk 8.6 以上を備えた Python が必要です。`.app` にまとめる場合は `pip install 'pyinstaller>=6,<7'` のあと `zsh tools/build_mac_app.sh`（`dist/` にできます）。

1. 左の「ロゴスロット」から差し替え先を選び、「差し替え画像を選ぶ…」で画像を開く
2. GBA にデータ通信できる USB ケーブルを挿し、GBA の電源を入れて「再検出」
3. 「ロゴを書き込む…」の確認画面で画像と書き込み先を確かめて書き込む

## 使い方（CLI）

```sh
PYTHONPATH=src .venv-mac/bin/python -m ipsmax detect
PYTHONPATH=src .venv-mac/bin/python -m ipsmax prepare samples/stripes.ppm --slot 4 --preview /tmp/preview.png
PYTHONPATH=src .venv-mac/bin/python -m ipsmax upload samples/stripes.ppm --slot 10 --log upload-log.txt
PYTHONPATH=src .venv-mac/bin/python -m unittest discover -s tests -v
```

`upload` は対話プロンプトで `WRITE 10` のように入力したときだけ送信します。自動の再試行はしません。詳しくは [docs/commands.md](docs/commands.md)。

## ギャラリー（プリセット画像）

Chip of Theseus の Web 版ツールと同じプリセットを選べますが、画像は各社の名称・マークを含むため**このリポジトリには入れていません**。使う場合は [NOTICE](src/ipsmax/gallery_assets/NOTICE.md) の手順で上流から `Logo_*.png` を置いてください。公開されているロゴ画像は [Club-Michas のロゴ集](https://github.com/Club-Michas/AGB-IPS-MAX-Display-Logos/releases/tag/v1.2) などでも探せます。

## 検証の状況

- 確認した機材: 初代 GBA（AGB-001）＋ AGB IPS MAX ＋ 1800 mAh USB-C バッテリーモジュール、Apple Silicon の Mac（macOS 26.5）
- スロット 03 への書き込みと、電源を入れ直してもロゴが残ることを実機で確認しました
- スロット 11〜15、ほかの基板リビジョン、Windows・Linux での動作は確認していません

## 注意

- ロゴの書き込みは取り消せません（前のロゴは読み出せません）。自己責任で使ってください。無保証です
- FunnyPlaying・任天堂とは関係のない非公式のツールです

## 資料とライセンス

- 通信の手順は、Chip of Theseus の [better-funnyplaying-gba-max-logo-tool](https://github.com/ChipOfTheseus/better-funnyplaying-gba-max-logo-tool)（AGPL-3.0、確認したコミット 6a852f9）のソースを読んで組み立て、実機の送受信で確かめました
- そのため、このツールも **GNU AGPL v3.0** で公開します（[LICENSE](LICENSE)）

[ハードウェア](docs/hardware.md) · [プロトコル](docs/protocol.md) · [コマンド](docs/commands.md) · [調査記録](docs/research.md) · [ロードマップ](docs/roadmap.md)
