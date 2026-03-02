import customtkinter as ctk
import os
from PIL import Image
from analyzer import MediaAnalyzer
import threading

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class MediaApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Pro AI Media Studio")
        self.geometry("1400x850")
        self.analyzer = MediaAnalyzer()
        self.selected_item = None
        self.current_folder = None

        # Main Layout: Sidebar, Center, Right
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # --- Sidebar (Left) ---
        self.sidebar = ctk.CTkFrame(self, width=280, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_rowconfigure(10, weight=1)

        self.logo = ctk.CTkLabel(self.sidebar, text="STUDIO AI", font=ctk.CTkFont(size=22, weight="bold"))
        self.logo.grid(row=0, column=0, padx=20, pady=25)

        self.btn_all = ctk.CTkButton(self.sidebar, text="All Media", command=lambda: self.show_library())
        self.btn_all.grid(row=1, column=0, padx=20, pady=5, sticky="ew")

        self.btn_import = ctk.CTkButton(self.sidebar, text="Import Folders", fg_color="#2b719e", command=self.show_import)
        self.btn_import.grid(row=2, column=0, padx=20, pady=5, sticky="ew")

        self.btn_sim = ctk.CTkButton(self.sidebar, text="AI Similar Search", command=self.show_similarity)
        self.btn_sim.grid(row=3, column=0, padx=20, pady=5, sticky="ew")

        ctk.CTkLabel(self.sidebar, text="Folders", font=ctk.CTkFont(weight="bold")).grid(row=4, column=0, padx=20, pady=(15, 0), sticky="w")
        self.folder_scroll = ctk.CTkScrollableFrame(self.sidebar, height=200)
        self.folder_scroll.grid(row=5, column=0, padx=20, pady=5, sticky="ew")

        ctk.CTkLabel(self.sidebar, text="Collections", font=ctk.CTkFont(weight="bold")).grid(row=6, column=0, padx=20, pady=(15, 0), sticky="w")
        self.coll_scroll = ctk.CTkScrollableFrame(self.sidebar, height=150)
        self.coll_scroll.grid(row=7, column=0, padx=20, pady=5, sticky="ew")

        self.new_coll_btn = ctk.CTkButton(self.sidebar, text="+ New Collection", height=24, command=self.create_collection_dialog)
        self.new_coll_btn.grid(row=8, column=0, padx=20, pady=5)

        # --- Center Content (Grid + Toolbar) ---
        self.center_frame = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self.center_frame.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
        self.center_frame.grid_columnconfigure(0, weight=1)
        self.center_frame.grid_rowconfigure(1, weight=1)

        # Toolbar
        self.toolbar = ctk.CTkFrame(self.center_frame, height=50)
        self.toolbar.grid(row=0, column=0, sticky="ew", padx=5, pady=(0, 10))

        self.search_bar = ctk.CTkEntry(self.toolbar, placeholder_text="Search library...", width=300)
        self.search_bar.pack(side="left", padx=10, pady=10)
        self.search_bar.bind("<Return>", lambda e: self.show_library())

        self.rating_filter = ctk.CTkOptionMenu(self.toolbar, values=["All Ratings", "5 Stars", "4 Stars", "3 Stars", "2 Stars", "1 Star"], width=120)
        self.rating_filter.pack(side="left", padx=5)

        self.color_filter = ctk.CTkOptionMenu(self.toolbar, values=["All Labels", "Red", "Green", "Blue", "Yellow"], width=120)
        self.color_filter.pack(side="left", padx=5)

        self.btn_filter = ctk.CTkButton(self.toolbar, text="Apply Filters", width=100, command=self.show_library)
        self.btn_filter.pack(side="left", padx=10)

        # Grid
        self.media_grid = ctk.CTkScrollableFrame(self.center_frame, label_text="Library Browser")
        self.media_grid.grid(row=1, column=0, sticky="nsew")
        for i in range(5): self.media_grid.grid_columnconfigure(i, weight=1)

        # --- Right Inspector (Properties) ---
        self.inspector = ctk.CTkFrame(self, width=320, corner_radius=0)
        self.inspector.grid(row=0, column=2, sticky="nsew")
        self.inspector.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(self.inspector, text="INSPECTOR", font=ctk.CTkFont(size=16, weight="bold")).grid(row=0, column=0, pady=20)

        self.thumb_preview = ctk.CTkLabel(self.inspector, text="Select Media", width=280, height=220, fg_color="#1e1e1e", corner_radius=8)
        self.thumb_preview.grid(row=1, column=0, padx=20, pady=10)

        # Rating Widget
        self.rate_frame = ctk.CTkFrame(self.inspector, fg_color="transparent")
        self.rate_frame.grid(row=2, column=0, pady=5)
        self.rate_var = ctk.IntVar(value=0)
        for i in range(1, 6):
            ctk.CTkRadioButton(self.rate_frame, text=str(i), variable=self.rate_var, value=i, width=40, command=self.update_properties).pack(side="left")

        # Color Label Widget
        self.color_var = ctk.StringVar(value="None")
        self.color_menu = ctk.CTkOptionMenu(self.inspector, values=["None", "Red", "Green", "Blue", "Yellow"], variable=self.color_var, command=lambda x: self.update_properties())
        self.color_menu.grid(row=3, column=0, padx=20, pady=10, sticky="ew")

        self.meta_box = ctk.CTkTextbox(self.inspector, height=350, width=280, font=ctk.CTkFont(size=12))
        self.meta_box.grid(row=4, column=0, padx=20, pady=10)
        self.meta_box.configure(state="disabled")

        self.theme_entry = ctk.CTkEntry(self.inspector, placeholder_text="Add tag (Theme)...")
        self.theme_entry.grid(row=5, column=0, padx=20, pady=5, sticky="ew")
        self.theme_entry.bind("<Return>", lambda e: self.add_tag_action())

        self.update_sidebar_data()
        self.show_library()

    def update_sidebar_data(self):
        # Update Folders
        for w in self.folder_scroll.winfo_children(): w.destroy()
        folders = self.analyzer.get_all_folders()
        for f in folders:
            name = os.path.basename(f) if f else "Root"
            btn = ctk.CTkButton(self.folder_scroll, text=f"📁 {name}", fg_color="transparent", anchor="w",
                               hover_color="#333333", command=lambda path=f: self.show_library(folder=path))
            btn.pack(fill="x")

        # Update Collections
        for w in self.coll_scroll.winfo_children(): w.destroy()
        cols = self.analyzer.list_collections()
        for c in cols:
            btn = ctk.CTkButton(self.coll_scroll, text=f"📦 {c.name}", fg_color="transparent", anchor="w",
                               command=lambda n=c.name: self.show_library(collection=n))
            btn.pack(fill="x")

    def create_collection_dialog(self):
        d = ctk.CTkInputDialog(text="Enter Collection Name:", title="New Collection")
        name = d.get_input()
        if name:
            self.analyzer.create_collection(name)
            self.update_sidebar_data()

    def show_import(self):
        self.clear_grid()
        f = ctk.CTkFrame(self.media_grid)
        f.grid(row=0, column=0, columnspan=5, pady=100)
        ctk.CTkLabel(f, text="IMPORT MEDIA LIBRARY", font=ctk.CTkFont(size=20)).pack(pady=20)
        e = ctk.CTkEntry(f, width=500, placeholder_text="Enter absolute path to media folder...")
        e.pack(pady=10, padx=50)

        status = ctk.CTkLabel(f, text="")
        status.pack()

        def run_scan():
            p = e.get()
            if os.path.isdir(p):
                def bg():
                    files = self.analyzer.scan_directory(p)
                    for i, (f_path, f_type) in enumerate(files):
                        self.analyzer.process_and_save(f_path, f_type)
                        self.after(0, lambda x=i, t=len(files): status.configure(text=f"Importing {x+1}/{t}..."))
                    self.after(0, self.finish_import)
                threading.Thread(target=bg, daemon=True).start()

        ctk.CTkButton(f, text="Start Import Process", command=run_scan).pack(pady=20)

    def finish_import(self):
        self.update_sidebar_data()
        self.show_library()

    def show_library(self, collection=None, folder=None):
        self.clear_grid()
        self.current_folder = folder

        # Get filters
        q = self.search_bar.get()
        r_str = self.rating_filter.get()
        rating = int(r_str[0]) if r_str and r_str[0].isdigit() else None
        color = self.color_filter.get()
        if color == "All Labels": color = None

        items = self.analyzer.search_items(
            query_text=q if q else None,
            collection_name=collection,
            folder_path=folder,
            rating=rating,
            color_label=color
        )

        for i, item in enumerate(items):
            row, col = divmod(i, 5)
            card = ctk.CTkFrame(self.media_grid, width=180, height=220, corner_radius=10)
            card.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")
            card.grid_propagate(False)

            # Thumbnail
            if item.thumbnail_path and os.path.exists(item.thumbnail_path):
                img = ctk.CTkImage(Image.open(item.thumbnail_path), size=(160, 120))
                btn = ctk.CTkButton(card, image=img, text="", fg_color="transparent", hover_color="#444444",
                                   command=lambda it=item: self.inspect_item(it))
                btn.pack(pady=10)
            else:
                btn = ctk.CTkButton(card, text="🎬" if item.file_type=='video' else "🖼️", font=ctk.CTkFont(size=40),
                                   height=120, command=lambda it=item: self.inspect_item(it))
                btn.pack(pady=10, fill="x", padx=10)

            # Info
            name_lbl = ctk.CTkLabel(card, text=item.filename, font=ctk.CTkFont(size=11), wraplength=160)
            name_lbl.pack(padx=5)

            # Rating stars display (simple)
            stars = "⭐" * (item.rating or 0)
            ctk.CTkLabel(card, text=stars, font=ctk.CTkFont(size=10), text_color="gold").pack()

    def inspect_item(self, item):
        self.selected_item = item
        # Update preview
        if item.thumbnail_path and os.path.exists(item.thumbnail_path):
            img = ctk.CTkImage(Image.open(item.thumbnail_path), size=(280, 210))
            self.thumb_preview.configure(image=img, text="")
        else:
            self.thumb_preview.configure(image=None, text="No Preview")

        # Update Rating/Color UI
        self.rate_var.set(item.rating or 0)
        self.color_var.set(item.color_label or "None")

        # Meta string
        meta = f"FILE PROPERTIES\n{'-'*20}\n"
        meta += f"ID: {item.id}\n"
        meta += f"Path: {item.filepath}\n"
        meta += f"Size: {item.file_size / 1024:.1f} KB\n"
        meta += f"Hash: {item.file_hash[:16]}...\n"

        themes = ", ".join([t.name for t in item.themes])
        meta += f"Tags: {themes}\n\n"

        meta += "METADATA\n"
        for k, v in (item.metadata_json or {}).items():
            meta += f"• {k}: {v}\n"

        self.meta_box.configure(state="normal")
        self.meta_box.delete("0.0", "end")
        self.meta_box.insert("0.0", meta)
        self.meta_box.configure(state="disabled")

    def update_properties(self):
        if self.selected_item:
            r = self.rate_var.get()
            c = self.color_var.get()
            if c == "None": c = None
            self.analyzer.update_item_properties(self.selected_item.id, rating=r, color_label=c)
            # Refresh the card in the library (full refresh for now for simplicity)
            # self.show_library(folder=self.current_folder)

    def add_tag_action(self):
        if self.selected_item:
            tag = self.theme_entry.get()
            if tag:
                self.analyzer.add_theme_to_item(self.selected_item.id, tag)
                self.theme_entry.delete(0, 'end')
                self.inspect_item(self.selected_item)

    def show_similarity(self):
        if not self.selected_item:
            self.show_library()
            return
        self.clear_grid()
        results = self.analyzer.find_similar(self.selected_item.id)
        # Re-use grid layout for results
        for i, (item, score) in enumerate(results):
            row, col = divmod(i, 5)
            card = ctk.CTkFrame(self.media_grid, width=180, height=220)
            card.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")
            if item.thumbnail_path:
                img = ctk.CTkImage(Image.open(item.thumbnail_path), size=(160, 120))
                ctk.CTkButton(card, image=img, text="", command=lambda it=item: self.inspect_item(it)).pack(pady=10)
            ctk.CTkLabel(card, text=f"{item.filename}\nMatch: {score:.2%}", font=ctk.CTkFont(size=10)).pack()

    def clear_grid(self):
        for w in self.media_grid.winfo_children(): w.destroy()

if __name__ == "__main__":
    app = MediaApp()
    app.mainloop()
