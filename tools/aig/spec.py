"""The rule format in numbers and names. docs/rule-style-guide.md explains the reasoning."""

# Fixed sections of a language file, in the order they must appear: (code, heading).
SECTIONS: tuple[tuple[str, str], ...] = (
    ("TOOL", "Tooling and formatting"),
    ("NAME", "Naming"),
    ("STRUCT", "Structure and idioms"),
    ("TYPE", "Types"),
    ("ERR", "Error handling"),
    ("TEST", "Testing"),
    ("DEP", "Dependencies"),
    ("DOC", "Documentation"),
    ("SEC", "Security"),
    ("PERF", "Performance"),
    ("CONC", "Concurrency"),
)
SECTION_CODES: tuple[str, ...] = tuple(code for code, _ in SECTIONS)

LEVELS: tuple[str, ...] = ("must", "should", "may")

# Size budgets that keep progressive disclosure honest.
TIER1_MAX_BODY_LINES = 150
ROUTER_MAX_LINES = 50
RULE_MAX_CHARS = 400

# Two rules whose word sets overlap at least this much (Jaccard) count as duplicates.
DUPLICATE_THRESHOLD = 0.8
DUPLICATE_MIN_WORDS = 4
