"""Desktop logo preparation and upload for macOS."""

import tkinter as tk
from datetime import datetime
from pathlib import Path
from queue import Empty, Queue
from subprocess import SubprocessError
from tempfile import TemporaryDirectory
from threading import Thread
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageOps, ImageTk

from . import gallery, images, macos, protocol, transport
from .slot_records import SLOTS, SlotRecord, SlotRecords


class ToolkitWindow:
    def __init__(self, root, records=None):
        self.root = root
        self.root.title("SORAXIOM IPS MAX Toolkit")
        self.root.minsize(970, 540)
        self.records = records if records is not None else SlotRecords.local()
        self.saved_logos = {slot: self.records.load(slot) for slot in SLOTS}
        self.thumbnails = {}
        self.path = None
        self.preset = None
        self.blocks = None
        self.preview = None
        self.devices = {}
        self.events = Queue()
        self.writing = False
        self.colors = tk.StringVar(value="4")
        self.dither = tk.BooleanVar(value=False)
        self.slot = tk.StringVar(value="1")
        self.port = tk.StringVar()
        self.filename = tk.StringVar(value="画像が選択されていません")
        self.gallery_selection = tk.StringVar(value="")
        self.statistics = tk.StringVar(value="960 × 80 px / 最大4色")
        self.slot_label = tk.StringVar()
        self.preview_label = tk.StringVar()
        self.status = tk.StringVar(value="USBを確認しています…")
        self.build()
        self.show_saved_logo()
        self.scan()
        self.root.after(50, self.handle_events)
        self.root.protocol("WM_DELETE_WINDOW", self.close)

    def build(self):
        frame = ttk.Frame(self.root, padding=20)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="SORAXIOM IPS MAX Toolkit", font=("Helvetica", 21, "bold")).pack(anchor="w")
        ttk.Label(frame, text="FunnyPlaying AGB IPS MAX  •  ロゴ転送").pack(anchor="w", pady=(3, 14))

        body = ttk.Frame(frame)
        body.pack(fill="both", expand=True)
        slots = ttk.LabelFrame(body, text="ロゴスロット", padding=10)
        slots.pack(side="left", fill="y", padx=(0, 14))
        ttk.Label(slots, text="このMacに記録した画像", wraplength=215).pack(anchor="w")
        self.slot_list = ttk.Treeview(slots, columns=("record",), height=10, selectmode="browse")
        self.slot_list.heading("#0", text="枠・画像")
        self.slot_list.heading("record", text="記録")
        self.slot_list.column("#0", width=137, minwidth=137, stretch=False)
        self.slot_list.column("record", width=76, minwidth=76, stretch=False)
        self.slot_list.pack(pady=(6, 8))
        for slot in SLOTS:
            self.slot_list.insert("", "end", iid=str(slot))
            self.update_slot_row(slot)
        self.slot_list.selection_set("1")
        self.slot_list.bind("<<TreeviewSelect>>", self.select_slot)
        self.register_button = ttk.Button(slots, text="今の画像を登録…", command=self.register_current)
        self.register_button.pack(anchor="w")
        ttk.Label(slots, text="登録はこのMacだけに保存されます。", wraplength=215).pack(anchor="w", pady=(6, 0))

        editor = ttk.Frame(body)
        editor.pack(side="left", fill="both", expand=True)
        ttk.Label(editor, textvariable=self.slot_label, font=("Helvetica", 15, "bold")).pack(anchor="w")
        setup = ttk.Frame(editor)
        setup.pack(fill="x")
        ttk.Button(setup, text="差し替え画像を選ぶ…", command=self.choose_image).pack(side="left")
        self.color_picker = ttk.Combobox(setup, values=("1", "2", "3", "4"), state="readonly",
                                         textvariable=self.colors, width=3)
        self.color_picker.pack(side="left", padx=(8, 3))
        self.color_picker.bind("<<ComboboxSelected>>", self.refresh_image)
        ttk.Label(setup, text="色").pack(side="left")
        ttk.Checkbutton(setup, text="ディザリング", variable=self.dither,
                        command=self.refresh_image).pack(side="left", padx=12)
        ttk.Button(setup, text="プレビューを保存…", command=self.save_preview).pack(side="right")

        gallery_row = ttk.Frame(editor)
        gallery_row.pack(fill="x", pady=(8, 0))
        ttk.Label(gallery_row, text="ギャラリー").pack(side="left", padx=(0, 8))
        self.gallery_picker = ttk.Combobox(
            gallery_row, textvariable=self.gallery_selection, state="readonly", width=38,
            values=tuple(preset.label for preset in gallery.available()),
        )
        self.gallery_picker.pack(side="left")
        self.gallery_picker.bind("<<ComboboxSelected>>", self.choose_preset)
        ttk.Label(gallery_row, text="Chip of Theseus · 14種類").pack(side="left", padx=8)

        ttk.Label(editor, textvariable=self.preview_label, wraplength=650).pack(anchor="w", pady=(10, 4))
        self.canvas = tk.Canvas(editor, width=672, height=56, background="#151b26", highlightthickness=0)
        self.canvas.pack(anchor="w", pady=(0, 4))
        ttk.Label(editor, textvariable=self.statistics).pack(anchor="w")

        device = ttk.LabelFrame(editor, text="書き込み先（一覧で選んだスロット）", padding=10)
        device.pack(fill="x", pady=(14, 12))
        self.port_picker = ttk.Combobox(device, textvariable=self.port, state="readonly", width=29)
        self.port_picker.pack(side="left")
        self.port_picker.bind("<<ComboboxSelected>>", self.update_write_button)
        ttk.Button(device, text="再検出", command=self.scan).pack(side="left", padx=5)
        self.write_button = ttk.Button(device, text="ロゴを書き込む…", command=self.confirm_write)
        self.write_button.pack(side="right")
        self.update_write_button()

        ttk.Label(editor, textvariable=self.status, wraplength=650).pack(anchor="w", pady=(0, 6))
        log_frame = ttk.Frame(editor)
        log_frame.pack(fill="both", expand=True)
        self.log = tk.Text(log_frame, height=7, wrap="none", font=("Menlo", 10), state="disabled")
        scroll = ttk.Scrollbar(log_frame, orient="vertical", command=self.log.yview)
        self.log.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.log.pack(side="left", fill="both", expand=True)
        ttk.Button(editor, text="通信ログを保存…", command=self.save_log).pack(anchor="e", pady=(6, 0))

    def update_slot_row(self, slot):
        record = self.saved_logos[slot]
        if record:
            thumb = ImageOps.pad(record.image, (105, 17), color="#151b26")
            self.thumbnails[slot] = ImageTk.PhotoImage(thumb)
            self.slot_list.item(str(slot), text=f"{slot:02d}", image=self.thumbnails[slot],
                                values=("手動登録" if record.source == "manual" else "送信記録",))
        else:
            self.slot_list.item(str(slot), text=f"{slot:02d}", values=("未確認",))

    def select_slot(self, _event=None):
        selection = self.slot_list.selection()
        if not selection or selection[0] == self.slot.get():
            return
        if self.writing:
            self.slot_list.selection_set(self.slot.get())
            return
        self.slot.set(selection[0])
        self.show_saved_logo()
        self.status.set("差し替えたい画像をファイルまたはギャラリーから選んでください。")

    def show_saved_logo(self):
        slot = int(self.slot.get())
        record = self.saved_logos[slot]
        self.slot_label.set(f"スロット {slot:02d}")
        self.path = self.preset = self.blocks = None
        self.gallery_selection.set("")
        self.filename.set("")
        self.colors.set("4")
        self.dither.set(False)
        self.preview = record.image if record else None
        self.statistics.set("")
        self.preview_label.set(f"登録済み画像 · {record.label}" if record else "現在の画像は未確認")
        self.draw_preview()
        self.update_write_button()

    def draw_preview(self):
        self.canvas.delete("all")
        if self.preview is None:
            self.canvas.create_text(336, 28, text="画像プレビュー", fill="#c7d1dc")
            return
        thumbnail = ImageOps.pad(self.preview, (672, 56), color="#151b26")
        self.preview_tk = ImageTk.PhotoImage(thumbnail)
        self.canvas.create_image(0, 0, anchor="nw", image=self.preview_tk)

    def register_current(self):
        if self.writing:
            return
        slot = int(self.slot.get())
        if not messagebox.askokcancel(
            "現在の画像を登録",
            f"スロット {slot} に入っていると分かっている画像を選びます。保存先はこのMacです。",
            parent=self.root,
        ):
            return
        selected = self.ask_logo_file("実機に入っている画像を選択")
        if selected:
            try:
                with Image.open(selected) as image:
                    preview = ImageOps.contain(ImageOps.exif_transpose(image).convert("RGB"), (960, 80))
                self.save_record(slot, SlotRecord(preview, Path(selected).name, "manual"))
            except (OSError, ValueError) as error:
                messagebox.showerror("画像を登録できませんでした", str(error), parent=self.root)
            else:
                self.show_saved_logo()
                self.status.set(f"スロット {slot} の画像をこのMacに登録しました。")

    def save_record(self, slot, record):
        self.records.save(slot, record)
        self.saved_logos[slot] = record
        self.update_slot_row(slot)

    def ask_logo_file(self, title):
        return filedialog.askopenfilename(
            parent=self.root, title=title,
            filetypes=[("ロゴ画像", "*.png *.jpg *.jpeg *.bmp *.ppm"), ("すべて", "*")],
        )

    def choose_image(self):
        if self.writing:
            return
        selected = self.ask_logo_file("差し替える画像を選択")
        if selected:
            self.load_image(Path(selected))

    def load_image(self, path):
        self.preset = None
        self.gallery_selection.set("")
        self.path = path
        self.filename.set(path.name)
        self.refresh_image()

    def choose_preset(self, _event=None):
        index = self.gallery_picker.current()
        if index < 0:
            return
        self.preset = gallery.available()[index]
        self.path = self.preset.path
        self.filename.set(self.preset.label)
        self.colors.set(str(self.preset.colors))
        self.dither.set(False)
        self.refresh_image()

    def refresh_image(self, _event=None):
        if self.path is None:
            return
        self.blocks = None
        self.preview = None
        self.statistics.set("960 × 80 px / 最大4色")
        self.preview_label.set(f"差し替えプレビュー · {self.filename.get()}")
        try:
            appearance = {}
            if self.preset:
                appearance = dict(background=self.preset.background, tint=self.preset.tint,
                                  brightness=self.preset.brightness)
            self.preview, palette, indices = images.convert(
                self.path, int(self.colors.get()), self.dither.get(), **appearance,
            )
            rle = protocol.encode_rle(indices)
            self.statistics.set(f"960 × 80 px / {len(palette)}色 / RLE {len(rle):,}バイト")
            self.blocks = protocol.upload_blocks(int(self.slot.get()), palette, rle)
            self.status.set("画像を変換しました。書き込む場合はGBAの電源をONにしてください。")
        except (OSError, ValueError) as error:
            self.status.set(f"この画像は送信できません。{error}")
        self.draw_preview()
        self.update_write_button()

    def save_preview(self):
        if self.preview is None:
            messagebox.showinfo("プレビュー", "先に画像を選択してください。", parent=self.root)
            return
        self.save_file("プレビューを保存", ".png", lambda path: self.preview.save(path))

    def save_log(self):
        self.save_file("通信ログを保存", ".txt",
                       lambda path: path.write_text(self.log.get("1.0", "end-1c"), encoding="utf-8"))

    def save_file(self, title, extension, save):
        path = filedialog.asksaveasfilename(parent=self.root, title=title, defaultextension=extension)
        if path:
            try:
                save(Path(path))
            except (OSError, ValueError) as error:
                messagebox.showerror(title, str(error), parent=self.root)

    @staticmethod
    def detect_ports():
        return {
            port: (device["location_id"], device["session_id"])
            for device in macos.detect()
            for port in device["ports"]
        }

    def scan(self):
        try:
            self.devices = self.detect_ports()
        except (OSError, SubprocessError, ValueError) as error:
            self.devices = {}
            self.status.set(f"USBの検出に失敗しました。{error}")
        else:
            self.status.set(f"USBポートを {len(self.devices)} 件検出しました。" if self.devices else
                            "USBポートが見つかりません。データ対応ケーブルを接続して再検出してください。")
        self.port_picker.configure(values=tuple(sorted(self.devices)))
        if self.port.get() not in self.devices:
            self.port.set(next(iter(self.devices)) if len(self.devices) == 1 else "")
        self.update_write_button()

    def update_write_button(self, _event=None):
        ready = self.blocks and self.port.get() in self.devices and not self.writing
        self.write_button.configure(state="normal" if ready else "disabled")

    def confirm_write(self):
        port = self.port.get()
        slot = int(self.slot.get())
        blocks = self.blocks
        if self.writing or not blocks or port not in self.devices:
            return
        identity = self.devices[port]
        if not messagebox.askyesno(
            "ロゴを書き込みますか？",
            f"画像: {self.filename.get()}\nポート: {port}\nスロット: {slot}\n\n"
            "GBAの電源がONであることを確認してください。このスロットの既存ロゴは上書きされます。",
            default="no", parent=self.root,
        ):
            return
        self.writing = True
        record = SlotRecord(self.preview, self.filename.get(), "upload")
        self.update_write_button()
        self.status.set(f"スロット {slot} に送信中です。USBケーブルと電源はそのままにしてください。")
        self.append_log(f"# {port} slot={slot} image={self.filename.get()}")
        Thread(target=self.run_transfer, args=(port, identity, blocks, slot, record), daemon=True).start()

    def run_transfer(self, port, identity, blocks, slot, record):
        def trace(direction, index, data):
            time = datetime.now().astimezone().isoformat(timespec="milliseconds")
            self.events.put(("log", f"{time} {direction} {index:02d} {len(data):3d} {data.hex(' ')}"))
        try:
            if self.detect_ports().get(port) != identity:
                raise ValueError("USBの接続が変わりました。再検出してください。")
            transport.upload(port, blocks, trace)
        except Exception as error:
            self.events.put(("error", str(error)))
        else:
            self.events.put(("done", (slot, record)))

    def append_log(self, line):
        self.log.configure(state="normal")
        self.log.insert("end", line + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def handle_events(self):
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == "log":
                    self.append_log(value)
                    continue
                self.writing = False
                if kind == "done":
                    slot, record = value
                    value = f"スロット {slot} の送信応答を受信しました。GBAで表示を確認してください。"
                    try:
                        self.save_record(slot, record)
                        self.show_saved_logo()
                    except (OSError, ValueError) as error:
                        value += f" このMacへの画像記録は保存できませんでした。{error}"
                self.status.set(value)
                self.append_log(f"# {kind}: {value}")
                self.update_write_button()
        except Empty:
            pass
        self.root.after(50, self.handle_events)

    def close(self):
        if self.writing:
            messagebox.showinfo("書き込み中", "送信が終わるまでお待ちください。", parent=self.root)
        else:
            self.root.destroy()


def main(*, smoke_test=False):
    root = tk.Tk()
    if not smoke_test:
        ToolkitWindow(root)
        root.mainloop()
        return

    problems = []
    with TemporaryDirectory() as directory:
        window = ToolkitWindow(root, SlotRecords(Path(directory)))

        def verify_window():
            try:
                assert root.winfo_viewable(), "Toolkit window is not visible"
                assert len(window.slot_list.get_children()) == 10
                window.save_record(3, SlotRecord(Image.new("RGB", (960, 80), "red"), "Test", "manual"))
                window.slot_list.selection_set("3")
                window.select_slot()
                assert window.preview.getpixel((0, 0)) == (255, 0, 0) and not window.blocks
                window.gallery_picker.current(0)
                window.choose_preset()
                assert window.blocks[0][:2] == b"\xaa\x53", "Wrong slot in upload header"
                assert window.records.load(3).label == "Test", "Preparing a replacement changed the saved record"
                print(f"Slot list and replacement preview ready; USB ports: {tuple(window.devices)}", flush=True)
            except Exception as error:
                problems.append(error)
            finally:
                root.destroy()

        root.after(500, verify_window)
        root.mainloop()
    if problems:
        raise RuntimeError("GUI startup test failed") from problems[0]


if __name__ == "__main__":
    main()
