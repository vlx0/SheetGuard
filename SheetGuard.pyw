"""Собирает CSV с явно выбранными столбцами."""

import csv
from io import StringIO
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText


MAX_BYTES = 4 * 1024 * 1024
MAX_COLUMNS = 160
MAX_ROWS = 20_000
SEPARATORS = {"Запятая": ",", "Точка с запятой": ";", "Табуляция": "\t"}


def read_table(path: Path, delimiter: str) -> list[list[str]]:
    with path.open("rb") as source:
        data = source.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("Таблица больше 4 МиБ.")
    rows = []
    source = StringIO(data.decode("utf-8-sig"), newline="")
    for row in csv.reader(source, delimiter=delimiter, strict=True):
        if not row:
            continue
        if not rows:
            if len(row) > MAX_COLUMNS or not all(cell.strip() for cell in row):
                raise ValueError("Первой строкой должны идти от 1 до 160 непустых заголовков.")
        elif len(row) != len(rows[0]):
            raise ValueError(f"Не совпало число столбцов в строке данных {len(rows)}.")
        rows.append(row)
        if len(rows) > MAX_ROWS + 1:
            raise ValueError("В таблице больше 20 000 строк данных.")
    if not rows:
        raise ValueError("Таблица пуста.")
    return rows


def csv_text(rows, columns, delimiter):
    if not columns:
        raise ValueError("Выберите хотя бы один столбец.")
    output = StringIO(newline="")
    writer = csv.writer(output, delimiter=delimiter, quoting=csv.QUOTE_ALL)
    for row in rows:
        writer.writerow(neutralize_cell(row[column]) for column in columns)
    return output.getvalue()


def neutralize_cell(text):
    if text.startswith(("\t", "\r", "\n")) or text.lstrip().startswith(
        ("=", "+", "-", "@", "＝", "＋", "－", "＠")
    ):
        return "'" + text
    return text


def write_new_table(path: Path, content: str):
    output = path.open("xb")
    try:
        with output:
            output.write(content.encode("utf-8-sig"))
    except OSError:
        path.unlink(missing_ok=True)
        raise


def main():
    window = tk.Tk()
    window.title("SheetGuard · Выбор столбцов CSV")
    window.geometry("800x520")
    window.minsize(560, 360)
    panel = ttk.Frame(window, padding=16)
    panel.pack(fill="both", expand=True)
    toolbar = ttk.Frame(panel)
    toolbar.pack(fill="x")
    delimiter = tk.StringVar(value="Запятая")
    ttk.Label(toolbar, text="Разделитель исходника").pack(side="left")
    separator = ttk.Combobox(
        toolbar, textvariable=delimiter, values=list(SEPARATORS), state="readonly", width=16,
    )
    separator.pack(side="left", padx=8)
    content = ttk.Panedwindow(panel, orient="horizontal")
    content.pack(fill="both", expand=True, pady=10)
    columns_frame = ttk.Frame(content)
    preview_frame = ttk.Frame(content)
    content.add(columns_frame, weight=1)
    content.add(preview_frame, weight=2)
    ttk.Label(columns_frame, text="Столбцы для копии").pack(anchor="w")
    scrollbar = ttk.Scrollbar(columns_frame, orient="vertical")
    scrollbar.pack(side="right", fill="y")
    choice = tk.Listbox(
        columns_frame, selectmode="extended", exportselection=False, width=25,
        yscrollcommand=scrollbar.set,
    )
    choice.pack(fill="both", expand=True)
    scrollbar.configure(command=choice.yview)
    ttk.Label(preview_frame, text="Первые пять строк результата").pack(anchor="w")
    preview = ScrolledText(preview_frame, height=8, state="disabled", wrap="word")
    preview.pack(fill="both", expand=True)
    status = tk.StringVar(value="Откройте таблицу CSV или TSV в UTF-8.")
    rows = []
    source_path = None

    def refresh(_event=None):
        selected = choice.curselection()
        preview.configure(state="normal")
        preview.delete("1.0", "end")
        if selected:
            preview.insert("1.0", csv_text(rows[:6], selected, ","))
        preview.configure(state="disabled")
        save.configure(state="normal" if selected else "disabled")

    def load():
        nonlocal rows, source_path
        rows = []
        choice.delete(0, "end")
        refresh()
        try:
            rows = read_table(source_path, SEPARATORS[delimiter.get()])
        except (OSError, ValueError, csv.Error) as error:
            status.set("Таблица не прочитана.")
            messagebox.showerror("SheetGuard", str(error), parent=window)
            return
        for title in rows[0]:
            choice.insert("end", title)
        status.set(f"Строк данных — {len(rows) - 1}. Отметьте нужные столбцы.")

    def open_source():
        nonlocal source_path
        filename = filedialog.askopenfilename(
            parent=window, filetypes=[("Таблицы", "*.csv *.tsv"), ("Все файлы", "*")],
        )
        if filename:
            source_path = Path(filename)
            if source_path.suffix.lower() == ".tsv":
                delimiter.set("Табуляция")
            load()

    def save_copy():
        selected = choice.curselection()
        name = filedialog.asksaveasfilename(
            parent=window, defaultextension=".csv", initialfile="shared.csv",
            filetypes=[("CSV", "*.csv")],
        )
        if name:
            try:
                write_new_table(Path(name), csv_text(rows, selected, ","))
            except (OSError, ValueError) as error:
                messagebox.showerror("SheetGuard", str(error), parent=window)
            else:
                status.set(f"Сохранено {Path(name).name}. Столбцов — {len(selected)}.")

    ttk.Button(toolbar, text="Открыть…", command=open_source).pack(side="left")
    save = ttk.Button(toolbar, text="Сохранить копию…", command=save_copy, state="disabled")
    save.pack(side="left", padx=8)
    ttk.Label(panel, textvariable=status).pack(anchor="w")
    choice.bind("<<ListboxSelect>>", refresh)
    separator.bind("<<ComboboxSelected>>", lambda _event: load() if source_path else None)
    window.mainloop()


if __name__ == "__main__":
    main()
