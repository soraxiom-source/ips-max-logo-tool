# USBとハードウェア

対象はAGB-001、FunnyPlaying AGB IPS MAX、1800 mAh USB-Cバッテリーモジュールの組み合わせ。Macはarm64、macOS 26.5.2（25F84）。USB 2.1ハブ配下で採取した。バッテリーモジュールと液晶制御基板は内部の接続線で接続する構成がメーカーの手順に記載されている。

| 項目 | IOKit実測 |
| --- | --- |
| 製品名・VID:PID | USB Serial · `1a86:7523` |
| USB・リンク速度 | `bcdUSB=0x0110` · 12 Mb/s |
| USBデバイスリリース | `bcdDevice=0x0264` |
| デバイスクラス／サブクラス／プロトコル | `ff/00/00` |
| 構成・制御EP最大パケット | 構成1、8バイト |
| インターフェース | #0、クラス／サブクラス／プロトコル `ff/01/02`、エンドポイント3個 |
| macOSドライバ | `com.apple.DriverKit.AppleUSBCHCOM` がバインド済み |
| ポート | `/dev/cu.usbserial-1110`、`/dev/tty.usbserial-1110` |

接続したまま本体をOFFからONへ切り替えても、IORegistryのセッションIDとポート名は維持された。GBA側のUSBを抜くとUSBデバイスと両ポートが消え、OFFのまま挿し直すと新しいUSBセッションに同じポート名が発行された。このMacでポートを生成するために追加ドライバは不要。VID/PIDとAppleのドライバからWCH CH340系のUSB-UARTと推定する。実装チップの刻印、液晶基板のリビジョン、エンドポイントのアドレス・転送種別は未取得。USBのリリース番号はブリッジの記述子値。

初回のOS上の列挙に続き、液晶コントローラからのUART応答もロゴ03の書き込み時に取得した。メーカーはロゴ書き込み時にGBAの電源ONを指定している。[FunnyPlaying USB-Cモジュールの手順](https://funnyplaying.com/blogs/gameboy-advance-news/tutorial-for-agb-ips-max-li-ion-rechargeable-battery-usb-c-module)

実機の電池室写真では、緑の基板に `USB-C V1.1` と記されている。写真は充電用USB-Cポートと液晶基板へ接続する黒いケーブルの電池側を示す。メーカー手順でも、このバッテリー基板と液晶裏の制御基板は別部品。USB-UARTの具体的な型番、液晶制御基板のリビジョンと保存メモリの刻印はこの写真では特定できない。UARTの応答は、その後の[ロゴ03の実機試験](research.md#スロット03への初回実機送信)で確認した。
