from decimal import Decimal, getcontext, ROUND_HALF_UP
import os
import sys
import datetime
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from owlready2 import get_ontology, onto_path

ONTOLOGY_FILENAME = "BasicShapesOntology.owl"
ONTOLOGY_DIR = os.getcwd()
getcontext().prec = 12
getcontext().rounding = ROUND_HALF_UP

def to_decimal(value):
    """Convert value to Decimal."""
    try:
        return Decimal(str(value))
    except Exception:
        return None

def fmt_decimal(d, places=6):
    """Format Decimal with trailing zeros removed."""
    q = Decimal(1).scaleb(-places)
    dq = d.quantize(q)
    s = format(dq.normalize(), 'f')
    return s

def load_ontology(ont_dir, filename):
    full_path = os.path.join(ont_dir, filename)
    if not os.path.exists(full_path):
        raise FileNotFoundError(f"Ontology file not found at: {full_path}")
    onto_path.append(ont_dir)
    onto = get_ontology(f"file://{full_path}").load()
    return onto

def gather_shapes(onto):
    """Return list of shape individuals with display labels."""
    shapes = []
    possible = []
    for name in ("Triangle", "Square", "Rectangle"):
        cls = getattr(onto, name, None)
        if cls:
            possible.append(cls)
    for cls in possible:
        for inst in cls.instances():
            label = inst.label.first() if inst.label else inst.name
            shapes.append((inst, label))
    return shapes

def get_formula_for_shape(shape_individual):
    """Return formula individual (if any) linked via hasFormula"""
    if hasattr(shape_individual, "hasFormula"):
        vals = list(shape_individual.hasFormula)
        if vals:
            return vals[0]
    return None

def get_steps_for_formula(formula_ind):
    """Return list of step individuals in order (as stored)"""
    if formula_ind is None:
        return []
    steps = list(formula_ind.hasStep) if hasattr(formula_ind, "hasStep") else []
    return steps

def get_measurement_example(shape_individual):
    """Return measurement individual linked with requiresMeasurement (if any)"""
    if hasattr(shape_individual, "requiresMeasurement"):
        vals = list(shape_individual.requiresMeasurement)
        if vals:
            return vals[0]
    return None

def calculate_area(shape_name, measurements):
    """Compute area based on shape type and measurements."""
    steps = []
    if shape_name.lower() == "triangle":
        base = to_decimal(measurements.get("base"))
        height = to_decimal(measurements.get("height"))
        if base is None or height is None:
            raise ValueError("Invalid base or height.")
        steps.append(f"Step 1: Multiply base and height: {fmt_decimal(base)} × {fmt_decimal(height)} = {fmt_decimal(base * height)}")
        mult = base * height
        steps.append(f"Step 2: Divide by 2: {fmt_decimal(mult)} ÷ 2 = {fmt_decimal(mult / Decimal(2))}")
        area = mult / Decimal(2)
        return steps, area

    if shape_name.lower() == "rectangle":
        length = to_decimal(measurements.get("length"))
        width = to_decimal(measurements.get("width"))
        if length is None or width is None:
            raise ValueError("Invalid length or width.")
        steps.append(f"Step 1: Multiply length and width: {fmt_decimal(length)} × {fmt_decimal(width)} = {fmt_decimal(length * width)}")
        area = length * width
        return steps, area

    if shape_name.lower() == "square":
        side = to_decimal(measurements.get("side"))
        if side is None:
            raise ValueError("Invalid side.")
        steps.append(f"Step 1: Multiply side by side: {fmt_decimal(side)} × {fmt_decimal(side)} = {fmt_decimal(side * side)}")
        area = side * side
        return steps, area

    raise ValueError("Unknown shape for calculation.")

class ShapeTutorApp:
    def __init__(self, root, ontology):
        self.root = root
        self.root.title("Basic Shapes ITS - Area Tutor")
        self.root.geometry("1000x800")
        self.root.resizable(True, True)
        self.onto = ontology

        self.style_gui()

        self.shapes = gather_shapes(self.onto)
        if not self.shapes:
            messagebox.showerror("Onto Error", "No shape individuals found in ontology. Ensure Triangle_Shape, Square_Shape, Rectangle_Shape exist.")
            root.destroy()
            return

        self.create_widgets()
        self.populate_shapes()

    def style_gui(self):
        style = ttk.Style()
        style.theme_use('clam')
        
        bg_color = "#f0f4f8"
        primary_color = "#2c3e50"
        accent_color = "#3498db"
        success_color = "#27ae60"
        
        style.configure('TFrame', background=bg_color)
        style.configure('TLabel', background=bg_color, foreground=primary_color, font=('Segoe UI', 10))
        style.configure('Title.TLabel', background=bg_color, foreground=primary_color, font=('Segoe UI', 14, 'bold'))
        style.configure('TLabelFrame', background=bg_color, foreground=primary_color, font=('Segoe UI', 11, 'bold'))
        style.configure('TLabelFrame.Label', background=bg_color, foreground=primary_color, font=('Segoe UI', 11, 'bold'))
        
        style.configure('TCombobox', font=('Segoe UI', 10))
        style.configure('TButton', font=('Segoe UI', 10, 'bold'))
        style.map('TButton',
                  background=[('active', accent_color)],
                  foreground=[('active', 'white')])
        
        style.configure('Accent.TButton', background=accent_color)
        style.map('Accent.TButton',
                  background=[('active', '#2980b9')])
        
        style.configure('Success.TButton', background=success_color)
        style.map('Success.TButton',
                  background=[('active', '#229954')])
        
        self.root.configure(bg=bg_color)

    def create_widgets(self):
        top = ttk.Frame(self.root, padding=8)
        top.grid(row=0, column=0, sticky="ew", padx=15, pady=15)
        ttk.Label(top, text="Select Shape:", style='Title.TLabel').grid(row=0, column=0, sticky="w")
        self.shape_combo = ttk.Combobox(top, state="readonly", width=30)
        self.shape_combo.grid(row=0, column=1, sticky="ew", padx=10)
        top.columnconfigure(1, weight=1)
        self.shape_combo.bind("<<ComboboxSelected>>", self.on_shape_selected)

        frm = ttk.LabelFrame(self.root, text="Formula & Description", padding=12)
        frm.grid(row=1, column=0, sticky="ew", padx=15, pady=(0, 10))
        self.formula_text = tk.Text(frm, height=5, width=80, wrap="word", font=('Segoe UI', 10), bg="#ffffff", fg="#2c3e50", relief="solid", borderwidth=1)
        self.formula_text.grid(row=1, column=0, sticky="ew", padx=2, pady=2)
        self.formula_text.configure(state="disabled")
        frm.columnconfigure(0, weight=1)

        meas_frame = ttk.LabelFrame(self.root, text="Measurements", padding=12)
        meas_frame.grid(row=2, column=0, sticky="ew", padx=15, pady=(0, 10))
        self.measure_entries = {}
        meas_frame.columnconfigure(1, weight=1)

        btn_frame = ttk.Frame(self.root, padding=8)
        btn_frame.grid(row=3, column=0, sticky="ew", padx=15, pady=(0, 10))
        self.calc_btn = ttk.Button(btn_frame, text="🧮 Compute Area", command=self.on_compute, style='Accent.TButton')
        self.calc_btn.grid(row=0, column=0, padx=6)
        self.save_btn = ttk.Button(btn_frame, text="💾 Save Result", command=self.save_result, state="disabled", style='Success.TButton')
        self.save_btn.grid(row=0, column=1, padx=6)
        self.show_onto_btn = ttk.Button(btn_frame, text="📋 Show Ontology Info", command=self.show_ontology_info)
        self.show_onto_btn.grid(row=0, column=2, padx=6)
        self.quit_btn = ttk.Button(btn_frame, text="❌ Quit", command=self.root.quit)
        self.quit_btn.grid(row=0, column=3, padx=6)
        btn_frame.columnconfigure(4, weight=1)

        out_frame = ttk.LabelFrame(self.root, text="Tutoring Output", padding=12)
        out_frame.grid(row=4, column=0, sticky="ewns", padx=15, pady=15)
        self.output_text = tk.Text(out_frame, height=16, width=100, wrap="word", font=('Courier New', 10), bg="#ffffff", fg="#2c3e50", relief="solid", borderwidth=1)
        self.output_text.grid(row=0, column=0, sticky="ewns", padx=2, pady=2)
        self.output_text.configure(state="disabled")
        out_frame.columnconfigure(0, weight=1)
        out_frame.rowconfigure(0, weight=1)
        
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(4, weight=1)

    def populate_shapes(self):
        labels = [label for (_, label) in self.shapes]
        self.shape_combo['values'] = labels
        if labels:
            self.shape_combo.current(0)
            self.on_shape_selected()

    def on_shape_selected(self, event=None):
        sel_idx = self.shape_combo.current()
        if sel_idx < 0:
            return
        self.current_shape_ind, label = self.shapes[sel_idx]
        formula = get_formula_for_shape(self.current_shape_ind)
        self.formula_text.configure(state="normal")
        self.formula_text.delete("1.0", tk.END)
        if formula:
            f_comment = formula.comment.first() if formula.comment else ""
            f_label = formula.label.first() if formula.label else formula.name
            self.formula_text.insert(tk.END, f"{f_label}\n{f_comment}")
        else:
            self.formula_text.insert(tk.END, "No formula associated with this shape in ontology.")
        self.formula_text.configure(state="disabled")

        self.build_measurement_inputs()
        self.clear_output()

    def build_measurement_inputs(self):
        for widgets in list(self.measure_entries.values()):
            for w in widgets:
                try:
                    w.destroy()
                except Exception:
                    pass
        self.measure_entries.clear()

        shape_type_name = self.current_shape_ind.is_a[0].name if self.current_shape_ind.is_a else self.current_shape_ind.name
        needed = []
        if shape_type_name.lower() == "triangle":
            needed = ["base", "height"]
        elif shape_type_name.lower() == "rectangle":
            needed = ["length", "width"]
        elif shape_type_name.lower() == "square":
            needed = ["side"]
        else:
            needed = []

        sample_measure = get_measurement_example(self.current_shape_ind)

        frame = self.root.nametowidget(self.root.winfo_children()[2].winfo_name())
        for child in frame.winfo_children():
            child.destroy()

        row = 0
        for m in needed:
            lbl = ttk.Label(frame, text=f"{m.capitalize()}:")
            lbl.grid(row=row, column=0, sticky="w", pady=6, padx=5)
            ent = ttk.Entry(frame, width=25, font=('Segoe UI', 10))
            ent.grid(row=row, column=1, sticky="ew", pady=6, padx=5)
            sample_label = ttk.Label(frame, text="", foreground="#7f8c8d", font=('Segoe UI', 9, 'italic'))
            sample_label.grid(row=row, column=2, sticky="w", padx=8)
            if sample_measure and hasattr(sample_measure, m):
                val = getattr(sample_measure, m)[0]
                sample_label.config(text=f"(example: {val})")
            self.measure_entries[m] = (lbl, ent, sample_label)
            row += 1

        frame.columnconfigure(1, weight=1)

        if not needed:
            ttk.Label(frame, text="No measurement requirements found for this shape.").grid(row=0, column=0)

    def clear_output(self):
        self.output_text.configure(state="normal")
        self.output_text.delete("1.0", tk.END)
        self.output_text.configure(state="disabled")
        self.save_btn.config(state="disabled")

    def append_output(self, text):
        self.output_text.configure(state="normal")
        self.output_text.insert(tk.END, text + "\n")
        self.output_text.configure(state="disabled")

    def on_compute(self):
        measurements = {}
        for name, (_, entry, _) in self.measure_entries.items():
            raw = entry.get().strip()
            if raw == "":
                messagebox.showwarning("Missing value", f"Please enter a value for {name}.")
                return
            try:
                d = Decimal(raw)
            except Exception:
                messagebox.showerror("Invalid input", f"Value for {name} must be a number.")
                return
            if d <= 0:
                messagebox.showerror("Invalid value", f"Value for {name} must be greater than zero.")
                return
            measurements[name] = d

        if not measurements and get_measurement_example(self.current_shape_ind):
            use_sample = messagebox.askyesno("Use example values?", "No measurements entered. Use example measurements from ontology?")
            if use_sample:
                sample = get_measurement_example(self.current_shape_ind)
                for prop in ("base","height","length","width","side"):
                    if hasattr(sample, prop):
                        measurements[prop] = to_decimal(getattr(sample, prop)[0])

        if not measurements:
            messagebox.showerror("No measurements", "No measurements provided or available to compute area.")
            return

        shape_class_name = self.current_shape_ind.is_a[0].name if self.current_shape_ind.is_a else self.current_shape_ind.name
        try:
            steps, area = calculate_area(shape_class_name, measurements)
        except Exception as e:
            messagebox.showerror("Calculation error", str(e))
            return

        self.clear_output()
        formula = get_formula_for_shape(self.current_shape_ind)
        if formula and formula.comment:
            self.append_output(f"Formula: {formula.comment.first()}")
        else:
            self.append_output("Formula: (not available in ontology)")

        self.append_output("")
        self.append_output("Step-by-step solution:")
        for s in steps:
            self.append_output(s)

        self.append_output("")
        self.append_output(f"Final area = {fmt_decimal(area)} (units squared)")
        self.latest_result = {
            "timestamp": datetime.datetime.now().isoformat(sep=' ', timespec='seconds'),
            "shape": self.current_shape_ind.label.first() if self.current_shape_ind.label else self.current_shape_ind.name,
            "measurements": {k: fmt_decimal(v) for k, v in measurements.items()},
            "steps": steps,
            "area": fmt_decimal(area),
            "formula": formula.comment.first() if formula and formula.comment else ""
        }
        self.save_btn.config(state="normal")

    def save_result(self):
        if not hasattr(self, "latest_result"):
            messagebox.showinfo("No result", "No result to save. Compute area first.")
            return
        default_name = f"area_result_{self.latest_result['shape'].replace(' ', '_')}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        file_path = filedialog.asksaveasfilename(defaultextension=".txt", initialfile=default_name, filetypes=[("Text files","*.txt")])
        if not file_path:
            return
        with open(file_path, "w", encoding="utf-8") as f:
            f.write("Basic Shapes ITS - Tutoring Result\n")
            f.write(f"Timestamp: {self.latest_result['timestamp']}\n")
            f.write(f"Shape: {self.latest_result['shape']}\n")
            f.write("\nMeasurements:\n")
            for k, v in self.latest_result["measurements"].items():
                f.write(f"  {k}: {v}\n")
            f.write("\nFormula:\n")
            f.write(f"  {self.latest_result['formula']}\n")
            f.write("\nSteps:\n")
            for st in self.latest_result["steps"]:
                f.write(f"  {st}\n")
            f.write(f"\nFinal area: {self.latest_result['area']} (units squared)\n")
        messagebox.showinfo("Saved", f"Result saved to {file_path}")

    def show_ontology_info(self):
        formula = get_formula_for_shape(self.current_shape_ind)
        info_lines = []
        info_lines.append(f"Shape: {self.current_shape_ind.label.first() if self.current_shape_ind.label else self.current_shape_ind.name}")
        if formula:
            f_label = formula.label.first() if formula.label else formula.name
            f_comment = formula.comment.first() if formula.comment else ""
            info_lines.append(f"Formula: {f_label}")
            info_lines.append(f"Details: {f_comment}")
            steps = get_steps_for_formula(formula)
            if steps:
                info_lines.append("Ontology Steps:")
                for idx, s in enumerate(steps, start=1):
                    comment = s.comment.first() if s.comment else s.name
                    info_lines.append(f"  {idx}. {comment}")
        else:
            info_lines.append("No formula defined in ontology for this shape.")
        info_win = tk.Toplevel(self.root)
        info_win.title("Ontology Info")
        info_win.geometry("700x400")
        text = tk.Text(info_win, width=80, height=24, wrap="word", font=('Segoe UI', 10), bg="#ffffff", fg="#2c3e50", relief="solid", borderwidth=1)
        text.pack(padx=12, pady=12, fill=tk.BOTH, expand=True)
        text.insert("1.0", "\n".join(info_lines))
        text.configure(state="disabled")

def main():
    try:
        onto = load_ontology(ONTOLOGY_DIR, ONTOLOGY_FILENAME)
    except Exception as e:
        print(f"ERROR loading ontology: {e}")
        sys.exit(1)

    root = tk.Tk()
    app = ShapeTutorApp(root, onto)
    root.mainloop()

if __name__ == "__main__":
    main()
