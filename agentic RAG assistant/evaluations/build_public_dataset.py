"""Download pinned, PSF-licensed docs. Query judgments are AI-authored/provisional."""

import hashlib
import json
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = "https://raw.githubusercontent.com/python/cpython/v3.13.0/"
QUESTIONS = {
    "argparse": [
        "How do I generate command line help?",
        "How do I mark a CLI argument as required?",
        "How can a flag accept only fixed choices?",
        "How do I support CLI subcommands?",
        "How do I parse arguments into a namespace?",
    ],
    "pathlib": [
        "How do I join filesystem path components with objects?",
        "How can I list directory contents using a path object?",
        "How do I recursively glob Python files?",
        "How do I read a file through a path object?",
        "How can I resolve an absolute path?",
    ],
    "json": [
        "How do I serialize Python data as JSON?",
        "How do I decode a JSON string?",
        "How can I indent serialized JSON?",
        "How can I customize encoding for unsupported objects?",
        "Which exception reports invalid JSON?",
    ],
    "csv": [
        "How do I read CSV rows into dictionaries?",
        "How do I write a header row?",
        "How can I use a nonstandard CSV delimiter?",
        "How can I detect a CSV dialect?",
        "Why open CSV files with an empty newline argument?",
    ],
    "sqlite3": [
        "How do I open a SQLite connection?",
        "How do I bind SQL values using placeholders?",
        "How do I commit and roll back transactions?",
        "How can database rows expose column names?",
        "How can I back up a SQLite database?",
    ],
    "logging": [
        "How do I emit an application warning?",
        "How can I send log records to a file?",
        "How do I set log severity levels?",
        "How do log handlers and formatters work?",
        "How do I include exception information in a log?",
    ],
    "datetime": [
        "How do I parse a date string using a format?",
        "How can I subtract two dates?",
        "What are aware and naive time objects?",
        "How can I format a date in ISO 8601?",
        "How can I convert between timezones?",
    ],
    "collections": [
        "Which container efficiently appends and removes at both ends?",
        "How do I count occurrences of each item?",
        "How can a dictionary supply a default value?",
        "How can I create a tuple with named fields?",
        "How can I combine several mappings into a single view?",
    ],
    "itertools": [
        "How can I generate combinations of elements?",
        "How can I flatten iterables lazily?",
        "How do I group consecutive items by a key?",
        "How do I make a Cartesian product?",
        "How can I slice an iterator without a list?",
    ],
    "functools": [
        "How do I memoize function results?",
        "How can I prefill arguments of a callable?",
        "How does a decorator preserve wrapped function metadata?",
        "How do I reduce an iterable with a binary function?",
        "How do I dispatch by the type of an argument?",
    ],
    "re": [
        "How can I search for a regular expression in text?",
        "How can I replace pattern matches?",
        "How can I extract named capture groups?",
        "How can I compile a regular expression?",
        "How do I match a whole string rather than its prefix?",
    ],
    "statistics": [
        "How do I compute sample standard deviation?",
        "How do I calculate a median?",
        "How do I calculate an arithmetic mean?",
        "How can I compute correlation?",
        "How can I fit a simple linear regression with the standard library?",
    ],
    "math": [
        "How can I round upward to an integer?",
        "How do I find the greatest common divisor?",
        "How do I compare floats approximately?",
        "How do I sum floats accurately?",
        "How do I compute Euclidean distance?",
    ],
    "random": [
        "How can I choose a random sequence element?",
        "How do I shuffle a list in place?",
        "How do I sample without replacement?",
        "How do I seed a pseudorandom generator?",
        "How can I generate Gaussian random numbers?",
    ],
    "hashlib": [
        "How do I compute a SHA256 digest?",
        "How do I incrementally update a hash?",
        "How do I derive a password key with PBKDF2?",
        "How do I hash an entire file?",
        "How can I get a hexadecimal hash digest?",
    ],
    "secrets": [
        "How do I generate a cryptographically secure URL safe token?",
        "How can I choose using cryptographic randomness?",
        "How do I compare secrets without timing leaks?",
        "How can I generate secure random bits?",
        "Which module should generate password reset tokens?",
    ],
    "tempfile": [
        "How do I create a temporary directory that cleans itself up?",
        "How do I securely create a named temporary file?",
        "How can a temporary file spill from memory to disk?",
        "How can I choose the directory for temporary storage?",
        "How do I control automatic temporary file deletion?",
    ],
    "subprocess": [
        "How can I run a child process and wait?",
        "How do I capture external command output?",
        "How can I time out a child process?",
        "How do I raise an error for a nonzero exit code?",
        "What are the security risks of invoking a shell?",
    ],
    "concurrent.futures": [
        "How do I submit work to a thread pool?",
        "How do I execute tasks in a process pool?",
        "How do I wait for futures as they finish?",
        "How can I cancel a future before it starts?",
        "How do I retrieve a worker exception?",
    ],
    "unittest": [
        "How can I discover test modules?",
        "How do I run setup before each test?",
        "How can I assert a function raises an exception?",
        "How do I skip a test conditionally?",
        "How do I run subtests with different inputs?",
    ],
}


def fetch(path):
    with urllib.request.urlopen(SOURCE + path, timeout=30) as r:
        return r.read()


def main():
    out = ROOT / "public_docs"
    out.mkdir(exist_ok=True)
    docs = []
    cases = []
    for module, queries in QUESTIONS.items():
        raw = fetch("Doc/library/" + module + ".rst")
        (out / (module + ".rst")).write_bytes(raw)
        docs.append(
            {
                "id": module,
                "title": "Python 3.13 " + module,
                "path": "public_docs/" + module + ".rst",
                "source_url": SOURCE + "Doc/library/" + module + ".rst",
                "sha256": hashlib.sha256(raw).hexdigest(),
                "license": "PSF License v2; see PSF-LICENSE.txt",
            }
        )
        for i, query in enumerate(queries, 1):
            cases.append(
                {
                    "id": f"{module}-{i}",
                    "query": query,
                    "relevant_documents": [module],
                    "judgment_status": "AI-authored provisional; not independently human-reviewed",
                }
            )
    (out / "PSF-LICENSE.txt").write_bytes(fetch("LICENSE"))
    (ROOT / "datasets/public_python.json").write_text(
        json.dumps(
            {
                "scope": "Python API document retrieval; not cross-domain classification",
                "source_version": "CPython v3.13.0",
                "judgment_provenance": "AI-assisted query authoring against known modules; no independent annotator. Engineering comparison only.",
                "documents": docs,
                "queries": cases,
            },
            indent=2,
        )
        + "\n"
    )
    print(f"Snapshotted {len(docs)} documents and {len(cases)} provisional queries")


if __name__ == "__main__":
    main()
