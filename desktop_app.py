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
        self.title("Pro Media Manager AI")
        self.geometry("1300x800")
        self.analyzer = MediaAnalyzer()
        self.selected_item = None

        # Main Layout: Sidebar, Center (Grid), Right (Inspector)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # 1. Sidebar
        self.sidebar = ctk.CTkFrame(self, width=250, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_rowconfigure(10, weight=1)

        self.logo_label = ctk.CTkLabel(self.sidebar, text="MEDIA MANAGER", font=ctk.CTkFont(size=20, weight="bold"))
        self.logo_label.grid(row=0, column=0, padx=20, pady=20)

        self.btn_dashboard = ctk.CTkButton(self.sidebar, text="Dashboard", command=self.show_dashboard)
        self.btn_dashboard.grid(row=1, column=0, padx=20, pady=10, sticky="ew")

        self.btn_library = ctk.CTkButton(self.sidebar, text="Library", command=self.show_library)
        self.btn_library.grid(row=2, column=0, padx=20, pady=10, sticky="ew")

        self.btn_scan = ctk.CTkButton(self.sidebar, text="Import Media", command=self.show_import)
        self.btn_scan.grid(row=3, column=0, padx=20, pady=10, sticky="ew")

        self.btn_sim = ctk.CTkButton(self.sidebar, text="Similar Media (AI)", command=self.show_similarity)
        self.btn_sim.grid(row=4, column=0, padx=20, pady=10, sticky="ew")

        self.collections_label = ctk.CTkLabel(self.sidebar, text="Collections", font=ctk.CTkFont(weight="bold"))
        self.collections_label.grid(row=5, column=0, padx=20, pady=(20, 5), sticky="w")

        self.coll_scroll = ctk.CTkScrollableFrame(self.sidebar, height=150)
        self.coll_scroll.grid(row=6, column=0, padx=20, pady=5, sticky="ew")
        self.update_collections_sidebar()

        self.new_coll_btn = ctk.CTkButton(self.sidebar, text="+ New Collection", width=100, height=24, command=self.create_collection_dialog)
        self.new_coll_btn.grid(row=7, column=0, padx=20, pady=5)

        # 2. Center Content
        self.center_frame = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self.center_frame.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
        self.center_frame.grid_columnconfigure(0, weight=1)
        self.center_frame.grid_rowconfigure(1, weight=1)

        self.search_bar = ctk.CTkEntry(self.center_frame, placeholder_text="Search media...", height=35)
        self.search_bar.grid(row=0, column=0, sticky="ew", padx=10, pady=(0, 10))
        self.search_bar.bind("<Return>", lambda e: self.show_library())

        self.media_grid = ctk.CTkScrollableFrame(self.center_frame, label_text="Media View")
        self.media_grid.grid(row=1, column=0, sticky="nsew")
        # Grid columns for media thumbnails
        for i in range(4): self.media_grid.grid_columnconfigure(i, weight=1)

        # 3. Right Inspector
        self.inspector = ctk.CTkFrame(self, width=300, corner_radius=0)
        self.inspector.grid(row=0, column=2, sticky="nsew")
        self.inspector.grid_columnconfigure(0, weight=1)

        self.inspect_label = ctk.CTkLabel(self.inspector, text="Properties", font=ctk.CTkFont(size=16, weight="bold"))
        self.inspect_label.grid(row=0, column=0, pady=20)

        self.thumb_preview = ctk.CTkLabel(self.inspector, text="No Selection", width=250, height=200, fg_color="gray30")
        self.thumb_preview.grid(row=1, column=0, padx=20, pady=10)

        self.meta_box = ctk.CTkTextbox(self.inspector, height=300, width=260)
        self.meta_box.grid(row=2, column=0, padx=20, pady=10)
        self.meta_box.configure(state="disabled")

        self.theme_entry = ctk.CTkEntry(self.inspector, placeholder_text="Add tag...")
        self.theme_entry.grid(row=3, column=0, padx=20, pady=5, sticky="ew")
        self.add_tag_btn = ctk.CTkButton(self.inspector, text="Tag Media", command=self.add_tag_action)
        self.add_tag_btn.grid(row=4, column=0, padx=20, pady=5, sticky="ew")

        self.show_dashboard()

    def update_collections_sidebar(self):
        for w in self.coll_scroll.winfo_children(): w.destroy()
        cols = self.analyzer.list_collections()
        for c in cols:
            btn = ctk.CTkButton(self.coll_scroll, text=c.name, fg_color="transparent", anchor="w",
                               command=lambda n=c.name: self.show_library(collection=n))
            btn.pack(fill="x")

    def create_collection_dialog(self):
        dialog = ctk.CTkInputDialog(text="Collection Name:", title="New Collection")
        name = dialog.get_input()
        if name:
            self.analyzer.create_collection(name)
            self.update_collections_sidebar()

    def show_dashboard(self):
        self.clear_grid()
        items = self.analyzer.list_all_items()
        ctk.CTkLabel(self.media_grid, text="DASHBOARD OVERVIEW", font=ctk.CTkFont(size=24)).grid(row=0, column=0, columnspan=4, pady=50)
        ctk.CTkLabel(self.media_grid, text=f"Total Items: {len(items)}").grid(row=1, column=0, columnspan=4)

    def show_import(self):
        self.clear_grid()
        f = ctk.CTkFrame(self.media_grid)
        f.grid(row=0, column=0, columnspan=4, pady=50)
        ctk.CTkLabel(f, text="Select directory to scan").pack(pady=10)
        e = ctk.CTkEntry(f, width=400)
        e.pack(pady=10)

        def run_scan():
            p = e.get()
            if os.path.isdir(p):
                def bg_scan():
                    files = self.analyzer.scan_directory(p)
                    for f, t in files: self.analyzer.process_and_save(f, t)
                    self.after(0, self.show_library)
                threading.Thread(target=bg_scan, daemon=True).start()

        ctk.CTkButton(f, text="Scan Now", command=run_scan).pack(pady=10)

    def show_similarity(self):
        if not self.selected_item:
            self.show_library()
            return

        self.clear_grid()
        items_with_score = self.analyzer.find_similar(self.selected_item.id)

        for i, (item, score) in enumerate(items_with_score):
            row, col = divmod(i, 4)
            card = ctk.CTkFrame(self.media_grid, width=200, height=250)
            card.grid(row=row, column=col, padx=10, pady=10, sticky="nsew")
            card.grid_propagate(False)

            if item.thumbnail_path and os.path.exists(item.thumbnail_path):
                img = ctk.CTkImage(Image.open(item.thumbnail_path), size=(180, 140))
                btn = ctk.CTkButton(card, image=img, text="", fg_color="transparent", hover_color="gray40",
                                   command=lambda it=item: self.inspect_item(it))
                btn.pack(pady=5)
            else:
                btn = ctk.CTkButton(card, text="No Preview", height=140, command=lambda it=item: self.inspect_item(it))
                btn.pack(pady=5, fill="x")

            ctk.CTkLabel(card, text=f"{item.filename}\nScore: {score:.2f}", font=ctk.CTkFont(size=11), wraplength=180).pack()

    def show_library(self, collection=None):
        self.clear_grid()
        query = self.search_bar.get()
        items = self.analyzer.search_items(query_text=query if query else None, collection_name=collection)

        for i, item in enumerate(items):
            row, col = divmod(i, 4)
            card = ctk.CTkFrame(self.media_grid, width=200, height=250)
            card.grid(row=row, column=col, padx=10, pady=10, sticky="nsew")
            card.grid_propagate(False)

            if item.thumbnail_path and os.path.exists(item.thumbnail_path):
                img = ctk.CTkImage(Image.open(item.thumbnail_path), size=(180, 140))
                btn = ctk.CTkButton(card, image=img, text="", fg_color="transparent", hover_color="gray40",
                                   command=lambda it=item: self.inspect_item(it))
                btn.pack(pady=5)
            else:
                btn = ctk.CTkButton(card, text="No Preview", height=140, command=lambda it=item: self.inspect_item(it))
                btn.pack(pady=5, fill="x")

            ctk.CTkLabel(card, text=item.filename, font=ctk.CTkFont(size=11), wraplength=180).pack()

    def inspect_item(self, item):
        self.selected_item = item
        if item.thumbnail_path and os.path.exists(item.thumbnail_path):
            img = ctk.CTkImage(Image.open(item.thumbnail_path), size=(250, 200))
            self.thumb_preview.configure(image=img, text="")
        else:
            self.thumb_preview.configure(image=None, text="No Preview")

        meta = f"Name: {item.filename}\nType: {item.file_type}\nSize: {item.file_size} bytes\n\nMetadata:\n"
        for k, v in (item.metadata_json or {}).items(): meta += f"{k}: {v}\n"

        self.meta_box.configure(state="normal")
        self.meta_box.delete("0.0", "end")
        self.meta_box.insert("0.0", meta)
        self.meta_box.configure(state="disabled")

    def add_tag_action(self):
        if self.selected_item:
            tag = self.theme_entry.get()
            if tag:
                self.analyzer.add_theme_to_item(self.selected_item.id, tag)
                self.inspect_item(self.selected_item) # refresh view

    def clear_grid(self):
        for w in self.media_grid.winfo_children(): w.destroy()

if __name__ == "__main__":
    app = MediaApp()
    app.mainloop()
