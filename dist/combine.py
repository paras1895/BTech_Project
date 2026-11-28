from pathlib import Path

OUTPUT_FILE = Path("combined_code.txt")

EXCLUDED_DIRS = {
"pycache",
"node_modules",
".git",
".venv",
"venv",
"env",
".env",
"dist",
"build",
}

CODE_EXTENSIONS = {
".py", ".js", ".jsx", ".ts", ".tsx",
".html", ".htm", ".css", ".scss", ".sass",
".java", ".c", ".h", ".cpp", ".hpp",
".cs", ".go", ".rs", ".rb", ".php",
".swift", ".kt", ".kts",
".sh", ".bash", ".zsh", ".fish",
".sql", ".r", ".lua", ".pl",
".yaml", ".yml", ".xml",
".toml", ".ini", ".cfg",
".md", ".txt",
}


CODE_FILENAMES = {
"Dockerfile",
"Makefile",
"Procfile",
".gitignore",
".editorconfig",
".prettierrc",
".eslintrc",
}


EXCLUDED_FILES = {
"combine.py",
OUTPUT_FILE.name,
}

def is_code_file(path: Path) -> bool:
    return (
    path.name in CODE_FILENAMES
    or path.suffix.lower() in CODE_EXTENSIONS
    )

def is_excluded(path: Path, current_dir: Path) -> bool:
    """Check whether a path should be excluded."""

    # Exclude specific filenames
    if path.name in EXCLUDED_FILES:
        return True

    # Exclude anything inside an excluded directory
    try:
        relative_path = path.relative_to(current_dir)
    except ValueError:
        return True

    return any(part in EXCLUDED_DIRS for part in relative_path.parts)


def combine_code_files():
    current_dir = Path.cwd().resolve()
    output_file = current_dir / OUTPUT_FILE

    files_added = 0

    with output_file.open("w", encoding="utf-8") as output:

        for path in sorted(current_dir.rglob("*")):

            # Only files
            if not path.is_file():
                continue

            # Skip excluded files/directories
            if is_excluded(path, current_dir):
                continue

            # Only include code/config files
            if not is_code_file(path):
                continue

            try:
                content = path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, PermissionError, OSError):
                print(f"Skipping unreadable file: {path}")
                continue

            relative_path = path.relative_to(current_dir)

            output.write("\n")
            output.write("=" * 80)
            output.write("\n")
            output.write(f"FILE: {relative_path}\n")
            output.write("=" * 80)
            output.write("\n\n")
            output.write(content)
            output.write("\n")

            files_added += 1

    print(f"Combined {files_added} files into: {output_file}")


combine_code_files()
