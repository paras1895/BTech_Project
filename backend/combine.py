from pathlib import Path

# Output file
OUTPUT_FILE = Path("combined_code.txt")

# Directories to skip
EXCLUDED_DIRS = {
    "__pycache__",
    "node_modules",
    ".git",
    ".venv",
    "venv",
    "env",
    ".env",
    "dist",
    "build",
}

# File extensions considered source/code files
CODE_EXTENSIONS = {
    ".py", ".js", ".jsx", ".ts", ".tsx",
    ".html", ".htm", ".css", ".scss", ".sass",
    ".java", ".c", ".h", ".cpp", ".hpp",
    ".cs", ".go", ".rs", ".rb", ".php",
    ".swift", ".kt", ".kts",
    ".sh", ".bash", ".zsh", ".fish",
    ".sql", ".r", ".lua", ".pl",
    ".json", ".yaml", ".yml", ".xml",
    ".toml", ".ini", ".cfg",
    ".md", ".txt",
}

# File names with no extension that are often code/config files
CODE_FILENAMES = {
    "Dockerfile",
    "Makefile",
    "Procfile",
    ".gitignore",
    ".editorconfig",
    ".prettierrc",
    ".eslintrc",
}


def is_code_file(path: Path) -> bool:
    return (
        path.name in CODE_FILENAMES
        or path.suffix.lower() in CODE_EXTENSIONS
    )


def combine_code_files():
    current_dir = Path.cwd()
    files_added = 0

    with OUTPUT_FILE.open("w", encoding="utf-8") as output:
        for path in sorted(current_dir.rglob("*")):
            if not path.is_file():
                continue

            # Skip the output file itself
            if path.resolve() == OUTPUT_FILE.resolve():
                continue

            # Skip files inside excluded directories
            if any(directory in EXCLUDED_DIRS for directory in path.parts):
                continue

            # Include only likely code/config files
            if not is_code_file(path):
                continue

            try:
                content = path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, PermissionError, OSError):
                # Skip binary, inaccessible, or unreadable files
                continue

            relative_path = path.relative_to(current_dir)

            output.write(f"\n{'=' * 80}\n")
            output.write(f"FILE: {relative_path}\n")
            output.write(f"{'=' * 80}\n\n")
            output.write(content)
            output.write("\n")

            files_added += 1

    print(f"Combined {files_added} files into: {OUTPUT_FILE}")


if __name__ == "__main__":
    combine_code_files()
