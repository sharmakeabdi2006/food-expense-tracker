"""Food Expense Tracker — CustomTkinter desktop edition.

Install customtkinter in Thonny, then run this file alongside budget_data.json.
The original tracker and this version share the same JSON format.
"""
import json
import math
import os
import tempfile
from pathlib import Path
from tkinter import messagebox

import customtkinter as ctk


FILE = Path(__file__).resolve().with_name("budget_data.json")

BG = "#10151F"
SIDE = "#151C29"
CARD = "#1B2433"
ROW = "#202C3D"
LINE = "#303E50"
TEXT = "#F3F6FA"
MUTED = "#A7B5C8"
GREEN = "#54D6A5"
ACCENT = "#1D725B"
HOVER = "#258C70"
RED = "#FF929B"


def money(value):
    return f"${value:,.2f}"


def parse_amount(value):
    amount = float(value)
    if not math.isfinite(amount) or amount <= 0 or round(amount, 2) <= 0:
        raise ValueError("Enter a positive amount of at least $0.01.")
    return round(amount, 2)


def validate_week(week):
    budget = week["weekly_budget"]
    if isinstance(budget, bool) or not isinstance(budget, (int, float)) or not math.isfinite(budget) or budget <= 0:
        raise ValueError("Invalid weekly budget in the saved file.")
    if not isinstance(week["expenses"], list):
        raise ValueError("Invalid expense list in the saved file.")
    for expense in week["expenses"]:
        if not isinstance(expense["store"], str):
            raise ValueError("Invalid store name in the saved file.")
        amount = expense["amount"]
        if isinstance(amount, bool) or not isinstance(amount, (int, float)) or not math.isfinite(amount) or amount < 0:
            raise ValueError("Invalid expense amount in the saved file.")


def load_data(path=FILE):
    with path.open(encoding="utf-8") as file:
        data = json.load(file)
    validate_week(data)
    data.setdefault("weekly_history", [])
    if not isinstance(data["weekly_history"], list):
        raise ValueError("Invalid weekly history in the saved file.")
    for week in data["weekly_history"]:
        validate_week(week)
    return data


def save_data(data, path=FILE):
    """Write a temporary file first so a failed save cannot truncate the original."""
    temp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8",
                                         dir=path.parent, suffix=".tmp",
                                         prefix="budget_", delete=False) as file:
            temp = Path(file.name)
            json.dump(data, file, indent=4, allow_nan=False)
        os.replace(temp, path)
    finally:
        if temp is not None and temp.exists():
            temp.unlink()


def totals(week):
    budget = week["weekly_budget"]
    spent = round(sum(e["amount"] for e in week["expenses"]), 2)
    return budget, spent, round(budget - spent, 2)


class ExpenseTracker:
    def __init__(self, root):
        self.root = root
        self.data = None
        self.page = "dashboard"
        root.title("Food Expense Tracker")
        root.geometry("1090x690")
        root.minsize(850, 610)
        root.configure(fg_color=BG)

        try:
            self.data = load_data()
        except FileNotFoundError:
            pass
        except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError) as error:
            messagebox.showerror("Unable to load data",
                                 f"{error}\n\nYour original file has not been changed.",
                                 parent=root)
            root.destroy()
            return

        self.build_shell()
        if self.data is None:
            root.after(100, self.first_budget)
        else:
            self.render()

    def label(self, parent, text, size=14, color=TEXT, bold=False, **kwargs):
        return ctk.CTkLabel(parent, text=text, text_color=color,
                            font=ctk.CTkFont("Segoe UI", size, weight="bold" if bold else "normal"),
                            **kwargs)

    def button(self, parent, text, command, primary=False, **kwargs):
        colors = dict(fg_color=ACCENT if primary else ROW,
                      hover_color=HOVER if primary else LINE,
                      text_color=TEXT)
        colors["height"] = 38
        colors.update(kwargs)
        return ctk.CTkButton(parent, text=text, command=command,
                             corner_radius=9,
                             font=ctk.CTkFont("Segoe UI", 13, weight="bold"), **colors)

    def build_shell(self):
        self.root.grid_columnconfigure(1, weight=1)
        self.root.grid_rowconfigure(0, weight=1)
        sidebar = ctk.CTkFrame(self.root, width=204, corner_radius=0, fg_color=SIDE)
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)
        brand = ctk.CTkFrame(sidebar, fg_color=ACCENT, width=44, height=44, corner_radius=12)
        brand.pack(anchor="w", padx=22, pady=(29, 10))
        brand.pack_propagate(False)
        self.label(brand, "$", 25, bold=True).pack(expand=True)
        self.label(sidebar, "Food Expense", 20, bold=True).pack(anchor="w", padx=22)
        self.label(sidebar, "TRACKER", 11, color=MUTED, bold=True).pack(anchor="w", padx=22)
        nav = ctk.CTkFrame(sidebar, fg_color="transparent")
        nav.pack(fill="x", padx=12, pady=34)
        self.nav = {}
        for key, title in (("dashboard", "Overview"), ("history", "Weekly history")):
            button = self.button(nav, title, lambda p=key: self.navigate(p), anchor="w",
                                 fg_color="transparent", height=42)
            button.pack(fill="x", pady=3)
            self.nav[key] = button
        self.button(sidebar, "+  New week", self.new_week, primary=True).pack(fill="x", padx=16)
        self.label(sidebar, "Saved on this device", 11, MUTED).pack(side="bottom", anchor="w", padx=22, pady=24)

        self.content = ctk.CTkFrame(self.root, fg_color="transparent")
        self.content.grid(row=0, column=1, sticky="nsew", padx=28, pady=25)

    def navigate(self, page):
        if self.data is None:
            return
        self.page = page
        self.render()

    def render(self):
        for widget in self.content.winfo_children():
            widget.destroy()
        for key, button in self.nav.items():
            active = key == self.page
            button.configure(fg_color=ROW if active else "transparent",
                             text_color=GREEN if active else MUTED)
        if self.page == "dashboard":
            self.dashboard()
        else:
            self.history()

    def dashboard(self):
        budget, spent, remaining = totals(self.data)
        header = ctk.CTkFrame(self.content, fg_color="transparent")
        header.pack(fill="x", pady=(0, 20))
        self.button(header, "+  Add expense", self.add, primary=True, width=144).pack(side="right")
        self.label(header, "Overview", 30, bold=True).pack(anchor="w")
        self.label(header, f"Week {len(self.data['weekly_history']) + 1}  /  Current budget",
                   13, MUTED).pack(anchor="w")

        stats = ctk.CTkFrame(self.content, fg_color="transparent")
        stats.pack(fill="x")
        for i, (title, value, color) in enumerate((
            ("Weekly budget", budget, TEXT), ("Total spent", spent, TEXT),
            ("Remaining", remaining, GREEN if remaining >= 0 else RED)
        )):
            stats.grid_columnconfigure(i, weight=1, uniform="stats")
            card = ctk.CTkFrame(stats, fg_color=CARD, corner_radius=14,
                                border_width=1, border_color=LINE)
            card.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 6, 0 if i == 2 else 6))
            self.label(card, title, 13, MUTED).pack(anchor="w", padx=16, pady=(15, 3))
            self.label(card, money(value), 28, color, bold=True).pack(anchor="w", padx=16, pady=(0, 16))

        progress_card = ctk.CTkFrame(self.content, fg_color=CARD, corner_radius=14)
        progress_card.pack(fill="x", pady=14)
        top = ctk.CTkFrame(progress_card, fg_color="transparent")
        top.pack(fill="x", padx=17, pady=(13, 5))
        self.label(top, "Budget used", 13, bold=True).pack(side="left")
        ratio = spent / budget if budget else 0
        self.label(top, f"{ratio:.0%}", 13, RED if ratio > 1 else GREEN, bold=True).pack(side="right")
        bar = ctk.CTkProgressBar(progress_card, height=9, fg_color=LINE,
                                 progress_color=RED if ratio > 1 else GREEN)
        bar.pack(fill="x", padx=18, pady=(4, 15))
        bar.set(min(1, max(0, ratio)))

        panel = ctk.CTkFrame(self.content, fg_color=CARD, corner_radius=14)
        panel.pack(fill="both", expand=True)
        title_row = ctk.CTkFrame(panel, fg_color="transparent")
        title_row.pack(fill="x", padx=17, pady=(13, 7))
        self.label(title_row, "Current expenses", 18, bold=True).pack(side="left")
        self.label(title_row, f"{len(self.data['expenses'])} purchases", 12, MUTED).pack(side="right")
        if not self.data["expenses"]:
            self.label(panel, "No expenses yet", 17, bold=True).pack(pady=(28, 6))
            self.label(panel, "Add your first purchase to track this week's spending.", 13, MUTED).pack()
            return
        columns = ctk.CTkFrame(panel, fg_color="transparent")
        columns.pack(fill="x", padx=19, pady=(2, 3))
        columns.grid_columnconfigure(0, weight=1)
        self.label(columns, "Store", 12, MUTED).grid(row=0, column=0, sticky="w")
        self.label(columns, "Amount", 12, MUTED, width=95, anchor="e").grid(row=0, column=1)
        self.label(columns, "Actions", 12, MUTED, width=134, anchor="e").grid(row=0, column=2)
        rows = ctk.CTkScrollableFrame(panel, fg_color="transparent", corner_radius=0)
        rows.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        for i, expense in enumerate(self.data["expenses"]):
            row = ctk.CTkFrame(rows, fg_color=ROW, corner_radius=9)
            row.pack(fill="x", pady=3)
            row.grid_columnconfigure(0, weight=1)
            name = expense["store"]
            if len(name) > 31:
                name = name[:28] + "..."
            self.label(row, name, 14, bold=True, anchor="w").grid(row=0, column=0, sticky="ew", padx=10, pady=10)
            self.label(row, money(expense["amount"]), 14, bold=True, width=95, anchor="e").grid(row=0, column=1, sticky="e")
            self.button(row, "Edit", lambda n=i: self.edit(n), width=56, height=30,
                        fg_color=LINE).grid(row=0, column=2, padx=(12, 4))
            self.button(row, "Delete", lambda n=i: self.delete(n), width=66, height=30,
                        fg_color="#49313B", hover_color="#643D49", text_color=RED).grid(row=0, column=3, padx=(0, 9))

    def history(self):
        self.label(self.content, "Weekly history", 30, bold=True).pack(anchor="w")
        history = self.data["weekly_history"]
        self.label(self.content, f"{len(history)} completed weeks", 13, MUTED).pack(anchor="w", pady=(0, 20))
        if not history:
            card = ctk.CTkFrame(self.content, fg_color=CARD, corner_radius=14)
            card.pack(fill="both", expand=True)
            self.label(card, "No weekly history yet", 20, bold=True).pack(pady=(45, 8))
            self.label(card, "Start a new week to archive your current budget and purchases.", 13, MUTED).pack()
            return
        list_frame = ctk.CTkScrollableFrame(self.content, fg_color="transparent")
        list_frame.pack(fill="both", expand=True)
        for index in reversed(range(len(history))):
            week = history[index]
            budget, spent, remaining = totals(week)
            card = ctk.CTkFrame(list_frame, fg_color=CARD, corner_radius=14)
            card.pack(fill="x", pady=(0, 12))
            self.label(card, f"Week {index + 1}", 18, bold=True).pack(anchor="w", padx=18, pady=(14, 5))
            stats = ctk.CTkFrame(card, fg_color="transparent")
            stats.pack(fill="x", padx=18, pady=(0, 11))
            for col, (title, value, color) in enumerate((
                ("Budget", budget, TEXT), ("Spent", spent, TEXT),
                ("Remaining", remaining, GREEN if remaining >= 0 else RED)
            )):
                stats.grid_columnconfigure(col, weight=1, uniform="history")
                self.label(stats, title, 12, MUTED).grid(row=0, column=col, sticky="w")
                self.label(stats, money(value), 22, color, bold=True).grid(row=1, column=col, sticky="w")
            self.button(card, f"View {len(week['expenses'])} expenses",
                        lambda n=index: self.show_week(n), width=150).pack(anchor="w", padx=18, pady=(0, 14))

    def show_week(self, index):
        week = self.data["weekly_history"][index]
        window = ctk.CTkToplevel(self.root)
        window.title(f"Week {index + 1} expenses")
        window.geometry("470x390")
        window.transient(self.root)
        self.label(window, f"Week {index + 1} expenses", 22, bold=True).pack(anchor="w", padx=20, pady=16)
        rows = ctk.CTkScrollableFrame(window, fg_color=CARD)
        rows.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        if not week["expenses"]:
            self.label(rows, "No expenses recorded.", 14, MUTED).pack(pady=20)
        for expense in week["expenses"]:
            row = ctk.CTkFrame(rows, fg_color=ROW)
            row.pack(fill="x", pady=4)
            self.label(row, money(expense["amount"]), 14, bold=True).pack(side="right", padx=10, pady=10)
            self.label(row, expense["store"], 13, anchor="w", wraplength=240).pack(side="left", padx=10, pady=10)

    def form(self, title, fields, action_text, callback, description=None, cancel=None):
        """Display a rounded form with inline validation, not a classic Tk dialog."""
        window = ctk.CTkToplevel(self.root)
        window.title(title)
        window.configure(fg_color=BG)
        window.geometry(f"430x{210 + len(fields) * 78 + (28 if description else 0)}")
        window.resizable(False, False)
        window.transient(self.root)
        frame = ctk.CTkFrame(window, fg_color="transparent")
        frame.pack(fill="both", expand=True, padx=23, pady=20)
        self.label(frame, title, 24, bold=True).pack(anchor="w")
        if description:
            self.label(frame, description, 12, MUTED, wraplength=375, justify="left").pack(anchor="w", pady=(4, 10))
        entries = []
        for caption, value in fields:
            self.label(frame, caption, 13, MUTED).pack(anchor="w", pady=(10, 3))
            entry = ctk.CTkEntry(frame, height=39, fg_color=CARD, border_color=LINE,
                                 text_color=TEXT, corner_radius=8)
            entry.pack(fill="x")
            if value != "":
                entry.insert(0, str(value))
            entries.append(entry)
        error = self.label(frame, "", 12, RED, wraplength=375, justify="left")
        error.pack(anchor="w", pady=(8, 0))

        def dismiss():
            window.destroy()
            if cancel:
                cancel()

        def submit(event=None):
            try:
                success = callback(*(entry.get().strip() for entry in entries))
                if success:
                    window.destroy()
            except ValueError as exc:
                error.configure(text=str(exc))

        buttons = ctk.CTkFrame(frame, fg_color="transparent")
        buttons.pack(side="bottom", fill="x")
        self.button(buttons, "Cancel", dismiss, width=95).pack(side="left")
        self.button(buttons, action_text, submit, primary=True, width=130).pack(side="right")
        window.protocol("WM_DELETE_WINDOW", dismiss)
        window.bind("<Return>", submit)
        window.bind("<Escape>", lambda event: dismiss())
        window.after(100, lambda: (window.grab_set(), entries[0].focus_set()) if window.winfo_exists() else None)

    def commit(self, data):
        try:
            save_data(data)
        except (OSError, ValueError, TypeError) as error:
            messagebox.showerror("Save failed", str(error), parent=self.root)
            return False
        self.data = data
        self.render()
        return True

    def first_budget(self):
        def create(amount):
            return self.commit({"weekly_budget": parse_amount(amount), "expenses": [], "weekly_history": []})
        self.form("Set your weekly budget", [("Budget ($)", "")], "Get started",
                  create, cancel=self.root.destroy)

    def add(self):
        def create(store, amount):
            if not store:
                raise ValueError("Store name cannot be empty.")
            expense = {"store": store, "amount": parse_amount(amount)}
            return self.commit({**self.data, "expenses": self.data["expenses"] + [expense]})
        self.form("Add expense", [("Store", ""), ("Amount ($)", "")], "Add expense", create)

    def edit(self, index):
        old = self.data["expenses"][index]
        def update(store, amount):
            if not store:
                raise ValueError("Store name cannot be empty.")
            expenses = self.data["expenses"].copy()
            expenses[index] = {**old, "store": store, "amount": parse_amount(amount)}
            return self.commit({**self.data, "expenses": expenses})
        self.form("Edit expense", [("Store", old["store"]), ("Amount ($)", old["amount"])], "Save changes", update)

    def delete(self, index):
        expense = self.data["expenses"][index]
        if messagebox.askyesno("Delete expense", f"Delete {expense['store']} — {money(expense['amount'])}?",
                               parent=self.root):
            expenses = self.data["expenses"].copy()
            expenses.pop(index)
            self.commit({**self.data, "expenses": expenses})

    def new_week(self):
        if self.data is None:
            return
        def start(amount):
            budget = parse_amount(amount)
            previous = {"weekly_budget": self.data["weekly_budget"],
                        "expenses": self.data["expenses"].copy()}
            self.page = "dashboard"
            return self.commit({**self.data, "weekly_budget": budget, "expenses": [],
                                "weekly_history": self.data["weekly_history"] + [previous]})
        self.form("Start a new week", [("New budget ($)", "")], "Start week",
                  start, "Your current purchases and budget will be moved into weekly history.")


if __name__ == "__main__":
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("green")
    root = ctk.CTk()
    ExpenseTracker(root)
    root.mainloop()
