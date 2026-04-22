"""
Swim Workout Builder
- Enter workout details via a GUI (tkinter)
- Data stored in a structured dictionary / JSON file
- Export to a formatted PDF
"""

import json
import os
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import date
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT



# Data model helpers


def empty_workout():
    return {
        "date": str(date.today()),
        "team": "",
        "level": "Advanced",       # Advanced | Developing
        "emphasis": "",
        "sections": {
            "warmup":   {"label": "Warmup / Pre-set", "yards": 0, "items": []},
            "preset":   {"label": "Pre-set",          "yards": 0, "items": []},
            "main":     {"label": "Main Set",         "yards": 0, "items": []},
            "cooldown": {"label": "Cool Down",        "yards": 0, "items": []},
        },
        "total_yards": 0,
    }


def recalc_total(workout: dict):
    total = sum(
        sec["yards"] for sec in workout["sections"].values()
    )
    workout["total_yards"] = total



# PDF generator


NAVY   = colors.HexColor("#1A3A5C")
AQUA   = colors.HexColor("#00A3C4")
LGRAY  = colors.HexColor("#F0F4F8")
WHITE  = colors.white


def build_pdf(workout: dict, filepath: str):
    doc = SimpleDocTemplate(
        filepath,
        pagesize=letter,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "WorkoutTitle",
        fontSize=18, textColor=NAVY, fontName="Helvetica-Bold",
        spaceAfter=2,
    )
    subtitle_style = ParagraphStyle(
        "WorkoutSub",
        fontSize=11, textColor=AQUA, fontName="Helvetica-Bold",
        spaceAfter=6,
    )
    section_hdr_style = ParagraphStyle(
        "SectionHdr",
        fontSize=12, textColor=WHITE, fontName="Helvetica-Bold",
        leftIndent=6, spaceAfter=0,
    )
    item_style = ParagraphStyle(
        "Item",
        fontSize=10, textColor=colors.black, fontName="Helvetica-Bold",
        leftIndent=10, spaceAfter=1,
    )
    note_style = ParagraphStyle(
        "Note",
        fontSize=9, textColor=colors.HexColor("#444444"), fontName="Helvetica",
        leftIndent=24, spaceAfter=4,
    )
    meta_style = ParagraphStyle(
        "Meta",
        fontSize=9, textColor=colors.HexColor("#666666"), fontName="Helvetica",
    )

    story = []

    # Header
    story.append(Paragraph(
        f"Week of {workout['date']}   •   {workout.get('team', '')}",
        meta_style,
    ))
    story.append(Spacer(1, 4))
    story.append(Paragraph(
        f"{workout['level']} Workout  –  {workout['total_yards']:,} total yards",
        title_style,
    ))
    if workout.get("emphasis"):
        story.append(Paragraph(workout["emphasis"], subtitle_style))
    story.append(HRFlowable(width="100%", thickness=2, color=AQUA, spaceAfter=10))

    # Sections 
    for key, sec in workout["sections"].items():
        if not sec["items"]:
            continue

        # Section header row (colored background via Table)
        hdr_text = f"{sec['label']}  –  {sec['yards']:,} yards"
        hdr_para = Paragraph(hdr_text, section_hdr_style)
        hdr_table = Table([[hdr_para]], colWidths=["100%"])
        hdr_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), NAVY),
            ("TOPPADDING",    (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("LEFTPADDING",   (0, 0), (-1, -1), 8),
        ]))
        story.append(hdr_table)
        story.append(Spacer(1, 4))

        # Items
        for item in sec["items"]:
            story.append(Paragraph(item["description"], item_style))
            if item.get("notes"):
                story.append(Paragraph(item["notes"], note_style))

        story.append(Spacer(1, 10))

    doc.build(story)



# GUI


class WorkoutApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Swim Workout Builder")
        self.geometry("820x700")
        self.resizable(True, True)
        self.configure(bg="#EEF3F7")

        self.workout = empty_workout()
        self._build_ui()


    def _build_ui(self):
        #Top bar
        top = tk.Frame(self, bg="#1A3A5C", pady=10)
        top.pack(fill="x")
        tk.Label(top, text="🏊  Swim Workout Builder",
                 font=("Helvetica", 16, "bold"),
                 bg="#1A3A5C", fg="white").pack()

        # Scrollable canvas body
        body_frame = tk.Frame(self, bg="#EEF3F7")
        body_frame.pack(fill="both", expand=True, padx=10, pady=10)

        canvas = tk.Canvas(body_frame, bg="#EEF3F7", highlightthickness=0)
        scrollbar = ttk.Scrollbar(body_frame, orient="vertical", command=canvas.yview)
        self.scroll_frame = tk.Frame(canvas, bg="#EEF3F7")
        self.scroll_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        canvas.create_window((0, 0), window=self.scroll_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Mouse wheel
        canvas.bind_all("<MouseWheel>", lambda e: canvas.yview_scroll(-1*(e.delta//120), "units"))

        self._build_meta(self.scroll_frame)
        self._section_frames = {}
        for key, sec in self.workout["sections"].items():
            self._build_section(self.scroll_frame, key, sec)

        #Bottom buttons
        btn_bar = tk.Frame(self, bg="#EEF3F7", pady=8)
        btn_bar.pack(fill="x")
        self._btn(btn_bar, "💾  Save JSON", self._save_json, "#00A3C4").pack(side="left", padx=8)
        self._btn(btn_bar, "📂  Load JSON", self._load_json, "#1A3A5C").pack(side="left", padx=4)
        self._btn(btn_bar, "📄  Export PDF", self._export_pdf, "#27AE60").pack(side="right", padx=8)
        self._btn(btn_bar, "🗑  Clear All",  self._clear_all,  "#C0392B").pack(side="right", padx=4)

    def _btn(self, parent, text, cmd, color):
        return tk.Button(
            parent, text=text, command=cmd,
            bg=color, fg="white", font=("Helvetica", 10, "bold"),
            relief="flat", padx=10, pady=6, cursor="hand2",
        )

    # Meta section

    def _build_meta(self, parent):
        card = self._card(parent, "Workout Details")
        grid = tk.Frame(card, bg="white")
        grid.pack(fill="x", padx=10, pady=(0, 8))

        labels = ["Date", "Team / Club", "Level", "Focus / Emphasis"]
        self._meta_date    = self._field(grid, "Date",             0, self.workout["date"])
        self._meta_team    = self._field(grid, "Team / Club",      1, self.workout.get("team",""))
        self._meta_emphasis= self._field(grid, "Focus / Emphasis", 3, self.workout.get("emphasis",""))

        # Level dropdown
        tk.Label(grid, text="Level", bg="white",
                 font=("Helvetica", 9)).grid(row=2, column=0, sticky="w", pady=2)
        self._meta_level = ttk.Combobox(grid, values=["Advanced", "Developing", "Beginner"],
                                         state="readonly", width=20)
        self._meta_level.set(self.workout["level"])
        self._meta_level.grid(row=2, column=1, sticky="ew", padx=(4, 0), pady=2)
        grid.columnconfigure(1, weight=1)

    def _field(self, parent, label, row, default=""):
        tk.Label(parent, text=label, bg="white",
                 font=("Helvetica", 9)).grid(row=row, column=0, sticky="w", pady=2)
        var = tk.StringVar(value=default)
        e = tk.Entry(parent, textvariable=var, font=("Helvetica", 10), relief="solid", bd=1)
        e.grid(row=row, column=1, sticky="ew", padx=(4, 0), pady=2)
        return var

    #Section cards

    def _build_section(self, parent, key, sec):
        card = self._card(parent, sec["label"])
        self._section_frames[key] = {"card": card, "rows": []}

        top = tk.Frame(card, bg="white")
        top.pack(fill="x", padx=10, pady=(0, 4))
        tk.Label(top, text="Section yards:", bg="white", font=("Helvetica", 9)).pack(side="left")
        yards_var = tk.StringVar(value=str(sec["yards"]))
        tk.Entry(top, textvariable=yards_var, width=8,
                 font=("Helvetica", 10), relief="solid", bd=1).pack(side="left", padx=4)
        self._section_frames[key]["yards_var"] = yards_var

        # Item list
        item_frame = tk.Frame(card, bg="white")
        item_frame.pack(fill="x", padx=10)
        self._section_frames[key]["item_frame"] = item_frame

        for item in sec["items"]:
            self._add_item_row(key, item["description"], item.get("notes", ""))

        self._btn(card, "+ Add Item", lambda k=key: self._add_item_row(k), "#00A3C4").pack(
            anchor="w", padx=10, pady=6
        )

    def _add_item_row(self, section_key, desc="", notes=""):
        frame = self._section_frames[section_key]["item_frame"]
        row = tk.Frame(frame, bg="#F7FAFB", bd=1, relief="solid")
        row.pack(fill="x", pady=2)

        tk.Label(row, text="Description:", bg="#F7FAFB",
                 font=("Helvetica", 9, "bold")).grid(row=0, column=0, sticky="w", padx=4, pady=2)
        desc_var = tk.StringVar(value=desc)
        tk.Entry(row, textvariable=desc_var, font=("Helvetica", 10),
                 relief="flat", bg="white").grid(row=0, column=1, sticky="ew", padx=4, pady=2)

        tk.Label(row, text="Notes:", bg="#F7FAFB",
                 font=("Helvetica", 9)).grid(row=1, column=0, sticky="w", padx=4)
        notes_var = tk.StringVar(value=notes)
        tk.Entry(row, textvariable=notes_var, font=("Helvetica", 9),
                 relief="flat", bg="white", fg="#555").grid(row=1, column=1, sticky="ew", padx=4, pady=2)

        def remove():
            row.destroy()
            self._section_frames[section_key]["rows"].remove(entry)

        tk.Button(row, text="✕", command=remove, bg="#C0392B", fg="white",
                  font=("Helvetica", 9, "bold"), relief="flat", padx=4,
                  cursor="hand2").grid(row=0, column=2, rowspan=2, padx=4)

        row.columnconfigure(1, weight=1)
        entry = {"row": row, "desc": desc_var, "notes": notes_var}
        self._section_frames[section_key]["rows"].append(entry)

    # Card helper

    def _card(self, parent, title):
        outer = tk.Frame(parent, bg="#EEF3F7", pady=4)
        outer.pack(fill="x", padx=4, pady=2)
        card = tk.Frame(outer, bg="white", bd=1, relief="solid")
        card.pack(fill="x")
        tk.Label(card, text=title, bg="#1A3A5C", fg="white",
                 font=("Helvetica", 11, "bold"), anchor="w", padx=10,
                 pady=6).pack(fill="x")
        return card

    # Collect / sync

    def _collect(self):
        w = self.workout
        w["date"]     = self._meta_date.get().strip()
        w["team"]     = self._meta_team.get().strip()
        w["level"]    = self._meta_level.get()
        w["emphasis"] = self._meta_emphasis.get().strip()

        for key, sf in self._section_frames.items():
            try:
                w["sections"][key]["yards"] = int(sf["yards_var"].get() or 0)
            except ValueError:
                w["sections"][key]["yards"] = 0
            items = []
            for entry in sf["rows"]:
                d = entry["desc"].get().strip()
                n = entry["notes"].get().strip()
                if d:
                    items.append({"description": d, "notes": n})
            w["sections"][key]["items"] = items

        recalc_total(w)
        return w

    # Actions

    def _save_json(self):
        w = self._collect()
        fp = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json")],
            initialfile=f"workout_{w['date']}.json",
        )
        if fp:
            with open(fp, "w") as f:
                json.dump(w, f, indent=2)
            messagebox.showinfo("Saved", f"Workout saved to:\n{fp}")

    def _load_json(self):
        fp = filedialog.askopenfilename(filetypes=[("JSON files", "*.json")])
        if not fp:
            return
        with open(fp) as f:
            loaded = json.load(f)
        self.workout = loaded
        # Rebuild UI with loaded data
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()
        self._build_meta(self.scroll_frame)
        self._section_frames = {}
        for key, sec in self.workout["sections"].items():
            self._build_section(self.scroll_frame, key, sec)
        messagebox.showinfo("Loaded", "Workout loaded successfully.")

    def _export_pdf(self):
        w = self._collect()
        fp = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf")],
            initialfile=f"workout_{w['date']}.pdf",
        )
        if fp:
            try:
                build_pdf(w, fp)
                messagebox.showinfo("Exported", f"PDF saved to:\n{fp}")
            except Exception as e:
                messagebox.showerror("Error", str(e))

    def _clear_all(self):
        if messagebox.askyesno("Clear", "Clear all workout data?"):
            self.workout = empty_workout()
            for widget in self.scroll_frame.winfo_children():
                widget.destroy()
            self._build_meta(self.scroll_frame)
            self._section_frames = {}
            for key, sec in self.workout["sections"].items():
                self._build_section(self.scroll_frame, key, sec)






if __name__ == "__main__":
    app = WorkoutApp()
    app.mainloop()
