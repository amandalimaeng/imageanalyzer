import argparse
import sys
from analyzer import MediaAnalyzer

def main():
    parser = argparse.ArgumentParser(description="Media Analyzer CLI")
    subparsers = parser.add_subparsers(dest="command")

    # Scan command
    scan_parser = subparsers.add_parser("scan", help="Scan a directory for media files")
    scan_parser.add_argument("path", help="Path to the directory to scan")

    # List command
    subparsers.add_parser("list", help="List all cataloged media items")

    # Search command
    search_parser = subparsers.add_parser("search", help="Search for media items")
    search_parser.add_argument("--hash", help="Filter by file hash")
    search_parser.add_argument("--theme", help="Filter by theme name")
    search_parser.add_argument("--geo", action="store_true", help="Filter items with geo-location")

    # Add theme command
    theme_parser = subparsers.add_parser("add-theme", help="Add a theme to a media item")
    theme_parser.add_argument("item_id", type=int, help="ID of the media item")
    theme_parser.add_argument("theme", help="Name of the theme")

    args = parser.parse_args()
    analyzer = MediaAnalyzer()

    if args.command == "scan":
        print(f"Scanning directory: {args.path}")
        files = analyzer.scan_directory(args.path)
        print(f"Found {len(files)} files. Processing...")
        for filepath, file_type in files:
            item = analyzer.process_and_save(filepath, file_type)
            if item:
                print(f"Processed: {item.filename} (ID: {item.id})")
        print("Scan complete.")

    elif args.command == "list":
        items = analyzer.list_all_items()
        for item in items:
            themes = ", ".join([t.name for t in item.themes])
            print(f"ID: {item.id} | Name: {item.filename} | Type: {item.file_type} | Themes: [{themes}] | Geo: {item.latitude}, {item.longitude}")

    elif args.command == "search":
        items = analyzer.search_items(file_hash=args.hash, theme_name=args.theme, has_geo=args.geo)
        for item in items:
            themes = ", ".join([t.name for t in item.themes])
            print(f"ID: {item.id} | Name: {item.filename} | Type: {item.file_type} | Themes: [{themes}] | Geo: {item.latitude}, {item.longitude}")

    elif args.command == "add-theme":
        if analyzer.add_theme_to_item(args.item_id, args.theme):
            print(f"Theme '{args.theme}' added to item {args.item_id}")
        else:
            print(f"Failed to add theme to item {args.item_id}")

    else:
        parser.print_help()

if __name__ == "__main__":
    main()
