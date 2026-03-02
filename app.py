import streamlit as st
import pandas as pd
from analyzer import MediaAnalyzer
import os

st.set_page_config(page_title="Media Analyzer", layout="wide")

if 'analyzer' not in st.session_state:
    st.session_state.analyzer = MediaAnalyzer()

def main():
    st.sidebar.title("Media Analyzer")
    page = st.sidebar.radio("Go to", ["Dashboard", "Scan", "Library", "Map"])

    if page == "Dashboard":
        show_dashboard()
    elif page == "Scan":
        show_scan()
    elif page == "Library":
        show_library()
    elif page == "Map":
        show_map()

def show_dashboard():
    st.title("📊 Dashboard")
    items = st.session_state.analyzer.list_all_items()

    if not items:
        st.info("No items in the catalog. Go to Scan to add some!")
        return

    col1, col2, col3 = st.columns(3)
    df = pd.DataFrame([{
        'id': i.id,
        'file_type': i.file_type,
        'file_size': i.file_size,
        'has_geo': i.latitude is not None
    } for i in items])

    col1.metric("Total Items", len(items))
    col2.metric("Images", len(df[df['file_type'] == 'image']))
    col3.metric("Videos", len(df[df['file_type'] == 'video']))

    st.subheader("Recent Additions")
    st.dataframe(df.tail(10))

def show_scan():
    st.title("🔍 Scan Directory")
    path = st.text_input("Enter directory path to scan:")
    if st.button("Start Scan"):
        if os.path.isdir(path):
            with st.spinner("Scanning..."):
                files = st.session_state.analyzer.scan_directory(path)
                progress_bar = st.progress(0)
                for i, (filepath, file_type) in enumerate(files):
                    st.session_state.analyzer.process_and_save(filepath, file_type)
                    progress_bar.progress((i + 1) / len(files))
                st.success(f"Finished scanning {len(files)} files!")
        else:
            st.error("Invalid directory path.")

def show_library():
    st.title("📚 Media Library")

    col1, col2, col3 = st.columns(3)
    search_hash = col1.text_input("Search by Hash")
    search_theme = col2.text_input("Search by Theme")
    has_geo = col3.checkbox("Only with GPS")

    if st.button("Search"):
        items = st.session_state.analyzer.search_items(
            file_hash=search_hash if search_hash else None,
            theme_name=search_theme if search_theme else None,
            has_geo=has_geo
        )
    else:
        items = st.session_state.analyzer.list_all_items()

    for item in items:
        with st.expander(f"{item.filename} (ID: {item.id})"):
            c1, c2 = st.columns([1, 2])
            if item.file_type == 'image':
                c1.image(item.filepath, use_container_width=True)

            c2.write(f"**Path:** {item.filepath}")
            c2.write(f"**Type:** {item.file_type}")
            c2.write(f"**Hash:** `{item.file_hash}`")
            c2.write(f"**GPS:** {item.latitude}, {item.longitude}")

            themes = ", ".join([t.name for t in item.themes])
            c2.write(f"**Themes:** {themes}")

            new_theme = c2.text_input("Add theme", key=f"theme_{item.id}")
            if c2.button("Add", key=f"btn_{item.id}"):
                if new_theme:
                    st.session_state.analyzer.add_theme_to_item(item.id, new_theme)
                    st.rerun()

def show_map():
    st.title("🗺️ Geo Location Map")
    items = st.session_state.analyzer.search_items(has_geo=True)
    if not items:
        st.warning("No items with GPS data found.")
        return

    map_data = pd.DataFrame([{
        'lat': i.latitude,
        'lon': i.longitude,
        'name': i.filename
    } for i in items])

    st.map(map_data)

if __name__ == "__main__":
    main()
