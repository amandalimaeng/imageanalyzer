import customtkinter as ctk
import os
from PIL import Image
from analyzer import MediaAnalyzer
import threading

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Media Analyzer AI Desktop")
        self.geometry("1100x700")

        self.analyzer = MediaAnalyzer()

        # set grid layout 1x2
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        # load images with light and dark mode image
        image_path = os.path.join(os.path.dirname(os.path.realpath(__file__)), "test_images")
        self.logo_image = ctk.CTkImage(Image.open(os.path.join(image_path, "CustomTkinter_logo_orange.png")), size=(26, 26)) if os.path.exists(os.path.join(image_path, "CustomTkinter_logo_orange.png")) else None

        # create navigation frame
        self.navigation_frame = ctk.CTkFrame(self, corner_radius=0)
        self.navigation_frame.grid(row=0, column=0, sticky="nsew")
        self.navigation_frame.grid_rowconfigure(5, weight=1)

        self.navigation_frame_label = ctk.CTkLabel(self.navigation_frame, text="  Media Analyzer AI",
                                                 compound="left", font=ctk.CTkFont(size=15, weight="bold"))
        self.navigation_frame_label.grid(row=0, column=0, padx=20, pady=20)

        self.home_button = ctk.CTkButton(self.navigation_frame, corner_radius=0, height=40, border_spacing=10, text="Dashboard",
                                               fg_color="transparent", text_color=("gray10", "gray90"), hover_color=("gray70", "gray30"),
                                               anchor="w", command=self.home_button_event)
        self.home_button.grid(row=1, column=0, sticky="ew")

        self.scan_button = ctk.CTkButton(self.navigation_frame, corner_radius=0, height=40, border_spacing=10, text="Scan Directory",
                                                      fg_color="transparent", text_color=("gray10", "gray90"), hover_color=("gray70", "gray30"),
                                                      anchor="w", command=self.scan_button_event)
        self.scan_button.grid(row=2, column=0, sticky="ew")

        self.library_button = ctk.CTkButton(self.navigation_frame, corner_radius=0, height=40, border_spacing=10, text="Library",
                                                      fg_color="transparent", text_color=("gray10", "gray90"), hover_color=("gray70", "gray30"),
                                                      anchor="w", command=self.library_button_event)
        self.library_button.grid(row=3, column=0, sticky="ew")

        self.similarity_button = ctk.CTkButton(self.navigation_frame, corner_radius=0, height=40, border_spacing=10, text="Similarity Search",
                                                      fg_color="transparent", text_color=("gray10", "gray90"), hover_color=("gray70", "gray30"),
                                                      anchor="w", command=self.similarity_button_event)
        self.similarity_button.grid(row=4, column=0, sticky="ew")

        self.appearance_mode_menu = ctk.CTkOptionMenu(self.navigation_frame, values=["Dark", "Light", "System"],
                                                                       command=self.change_appearance_mode_event)
        self.appearance_mode_menu.grid(row=6, column=0, padx=20, pady=20, sticky="s")

        # create home frame
        self.home_frame = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self.home_frame.grid_columnconfigure(0, weight=1)
        self.home_label = ctk.CTkLabel(self.home_frame, text="Dashboard", font=ctk.CTkFont(size=20, weight="bold"))
        self.home_label.grid(row=0, column=0, padx=20, pady=20)
        self.stats_label = ctk.CTkLabel(self.home_frame, text="Loading stats...", justify="left")
        self.stats_label.grid(row=1, column=0, padx=20, pady=10)

        # create scan frame
        self.scan_frame = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self.scan_frame.grid_columnconfigure(0, weight=1)
        self.scan_label = ctk.CTkLabel(self.scan_frame, text="Scan Directory", font=ctk.CTkFont(size=20, weight="bold"))
        self.scan_label.grid(row=0, column=0, padx=20, pady=20)
        self.path_entry = ctk.CTkEntry(self.scan_frame, placeholder_text="Enter directory path...", width=400)
        self.path_entry.grid(row=1, column=0, padx=20, pady=10)
        self.start_scan_button = ctk.CTkButton(self.scan_frame, text="Start Scan", command=self.start_scan_event)
        self.start_scan_button.grid(row=2, column=0, padx=20, pady=10)
        self.scan_progress = ctk.CTkProgressBar(self.scan_frame, width=400)
        self.scan_progress.grid(row=3, column=0, padx=20, pady=10)
        self.scan_progress.set(0)
        self.scan_status = ctk.CTkLabel(self.scan_frame, text="")
        self.scan_status.grid(row=4, column=0, padx=20, pady=10)

        # create library frame
        self.library_frame = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self.library_frame.grid_columnconfigure(0, weight=1)
        self.library_frame.grid_rowconfigure(3, weight=1)

        self.search_entry = ctk.CTkEntry(self.library_frame, placeholder_text="Search filenames...", width=400)
        self.search_entry.grid(row=0, column=0, padx=20, pady=10, sticky="ew")

        self.filter_frame = ctk.CTkFrame(self.library_frame, fg_color="transparent")
        self.filter_frame.grid(row=1, column=0, padx=20, pady=5, sticky="ew")
        self.theme_filter_entry = ctk.CTkEntry(self.filter_frame, placeholder_text="Filter by theme...")
        self.theme_filter_entry.pack(side="left", padx=5)
        self.geo_filter_cb = ctk.CTkCheckBox(self.filter_frame, text="Only with GPS")
        self.geo_filter_cb.pack(side="left", padx=5)

        self.search_button = ctk.CTkButton(self.library_frame, text="Search", command=self.update_library)
        self.search_button.grid(row=2, column=0, padx=20, pady=10)

        self.scrollable_frame = ctk.CTkScrollableFrame(self.library_frame, label_text="Media Library")
        self.scrollable_frame.grid(row=3, column=0, padx=20, pady=10, sticky="nsew")
        self.scrollable_frame.grid_columnconfigure(0, weight=1)

        # create similarity frame
        self.similarity_frame = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self.similarity_frame.grid_columnconfigure(0, weight=1)
        self.similarity_frame.grid_rowconfigure(2, weight=1)
        self.similarity_label = ctk.CTkLabel(self.similarity_frame, text="Similarity Search (AI)", font=ctk.CTkFont(size=20, weight="bold"))
        self.similarity_label.grid(row=0, column=0, padx=20, pady=20)
        self.sim_item_id_entry = ctk.CTkEntry(self.similarity_frame, placeholder_text="Enter Media ID to find similar items...")
        self.sim_item_id_entry.grid(row=1, column=0, padx=20, pady=10, sticky="ew")
        self.sim_search_btn = ctk.CTkButton(self.similarity_frame, text="Find Similar", command=self.run_similarity_search)
        self.sim_search_btn.grid(row=2, column=0, padx=20, pady=10)
        self.sim_results_frame = ctk.CTkScrollableFrame(self.similarity_frame, label_text="Similar Items")
        self.sim_results_frame.grid(row=3, column=0, padx=20, pady=10, sticky="nsew")
        self.sim_results_frame.grid_columnconfigure(0, weight=1)

        # select default frame
        self.select_frame_by_name("home")

    def select_frame_by_name(self, name):
        # set button color for selected button
        self.home_button.configure(fg_color=("gray75", "gray25") if name == "home" else "transparent")
        self.scan_button.configure(fg_color=("gray75", "gray25") if name == "scan" else "transparent")
        self.library_button.configure(fg_color=("gray75", "gray25") if name == "library" else "transparent")
        self.similarity_button.configure(fg_color=("gray75", "gray25") if name == "similarity" else "transparent")

        # show selected frame
        if name == "home":
            self.home_frame.grid(row=0, column=1, sticky="nsew")
        else:
            self.home_frame.grid_forget()
        if name == "scan":
            self.scan_frame.grid(row=0, column=1, sticky="nsew")
        else:
            self.scan_frame.grid_forget()
        if name == "library":
            self.library_frame.grid(row=0, column=1, sticky="nsew")
        else:
            self.library_frame.grid_forget()
        if name == "similarity":
            self.similarity_frame.grid(row=0, column=1, sticky="nsew")
        else:
            self.similarity_frame.grid_forget()

    def home_button_event(self):
        self.update_stats()
        self.select_frame_by_name("home")

    def scan_button_event(self):
        self.select_frame_by_name("scan")

    def library_button_event(self):
        self.update_library()
        self.select_frame_by_name("library")

    def similarity_button_event(self):
        self.select_frame_by_name("similarity")

    def update_stats(self):
        items = self.analyzer.list_all_items()
        total = len(items)
        images = len([i for i in items if i.file_type == 'image'])
        videos = len([i for i in items if i.file_type == 'video'])
        self.stats_label.configure(text=f"Total items: {total}\nImages: {images}\nVideos: {videos}")

    def start_scan_event(self):
        path = self.path_entry.get()
        if not os.path.isdir(path):
            self.scan_status.configure(text="Invalid directory!", text_color="red")
            return

        def scan_thread():
            self.start_scan_button.configure(state="disabled")
            self.scan_status.configure(text="Scanning...", text_color="white")
            files = self.analyzer.scan_directory(path)
            total = len(files)
            for i, (f, t) in enumerate(files):
                self.analyzer.process_and_save(f, t)
                self.scan_progress.set((i + 1) / total)
                self.scan_status.configure(text=f"Processed {i+1}/{total}")
            self.scan_status.configure(text="Scan complete!", text_color="green")
            self.start_scan_button.configure(state="normal")

        threading.Thread(target=scan_thread).start()

    def update_library(self):
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()

        query = self.search_entry.get()
        theme = self.theme_filter_entry.get()
        has_geo = self.geo_filter_cb.get()

        items = self.analyzer.search_items(
            query_text=query if query else None,
            theme_name=theme if theme else None,
            has_geo=bool(has_geo)
        )

        for i, item in enumerate(items):
            item_frame = ctk.CTkFrame(self.scrollable_frame)
            item_frame.grid(row=i, column=0, padx=10, pady=5, sticky="ew")
            item_frame.grid_columnconfigure(1, weight=1)

            label = ctk.CTkLabel(item_frame, text=f"{item.filename}\nType: {item.file_type}\nGPS: {item.latitude}, {item.longitude}", justify="left")
            label.grid(row=0, column=0, padx=10, pady=5)

            detail_btn = ctk.CTkButton(item_frame, text="Details", width=100, command=lambda it=item: self.show_details(it))
            detail_btn.grid(row=0, column=1, padx=10, pady=5, sticky="e")

    def show_details(self, item):
        # Toplevel window for details
        detail_window = ctk.CTkToplevel(self)
        detail_window.title(f"Details: {item.filename}")
        detail_window.geometry("600x600")

        txt = f"ID: {item.id}\nFile: {item.filepath}\nHash: {item.file_hash}\n\nMetadata:\n"
        meta = item.metadata_json or {}
        for k, v in meta.items():
            txt += f"{k}: {v}\n"

        textbox = ctk.CTkTextbox(detail_window, width=580, height=400)
        textbox.pack(padx=10, pady=10)
        textbox.insert("0.0", txt)
        textbox.configure(state="disabled")

        theme_entry = ctk.CTkEntry(detail_window, placeholder_text="Add theme...")
        theme_entry.pack(padx=10, pady=5)

        def add_t():
            t = theme_entry.get()
            if t:
                self.analyzer.add_theme_to_item(item.id, t)
                theme_entry.delete(0, 'end')

        ctk.CTkButton(detail_window, text="Add Theme", command=add_t).pack(padx=10, pady=5)

    def run_similarity_search(self):
        for widget in self.sim_results_frame.winfo_children():
            widget.destroy()

        item_id_str = self.sim_item_id_entry.get()
        if not item_id_str.isdigit():
            return

        similar = self.analyzer.find_similar(int(item_id_str))
        for i, (item, score) in enumerate(similar):
            item_frame = ctk.CTkFrame(self.sim_results_frame)
            item_frame.grid(row=i, column=0, padx=10, pady=5, sticky="ew")
            label = ctk.CTkLabel(item_frame, text=f"{item.filename} (Score: {score:.2f})", justify="left")
            label.pack(side="left", padx=10)
            ctk.CTkButton(item_frame, text="Details", width=80, command=lambda it=item: self.show_details(it)).pack(side="right", padx=10)

    def change_appearance_mode_event(self, new_appearance_mode):
        ctk.set_appearance_mode(new_appearance_mode)

if __name__ == "__main__":
    app = App()
    app.mainloop()
