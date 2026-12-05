"""Rebuild book.txt from the chapter files.

    python tools/build_book.py

The chapter files under chapters/ are the source of truth. This script reads
them in order and writes the whole manuscript to book.txt in the project's
code-style blueprint format. Edit the chapters, then run this again.
"""
import glob
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PARTS = {
    1: ("I", "The Hidden Self"),
    2: ("II", "The Unseen World"),
    3: ("III", "The Machines’ Mirror"),
    4: ("IV", "The Forgotten Genius of Ancients"),
    5: ("V", "Becoming the Unknown"),
}

TITLES = {
    1: "You Are Not Who You Think You Are",
    2: "The Lie in Your First Language",
    3: "Why You Believe Things You Don’t Really Believe",
    4: "The Thoughts Your Body Thinks Without You",
    5: "You’ve Already Decided—Free Will Just Takes Notes",
    6: "The Internet Knows When You’ll Cry—Before You Do",
    7: "What Trees Are Saying That You Can’t Hear",
    8: "The Planet Is Thinking—But Not With a Brain",
    9: "How Silence Becomes a Superpower",
    10: "What Babies Know That Adults Forget",
    11: "You Trained the Machines by Accident",
    12: "AI Reads Your Soul Through Your Syntax",
    13: "The Invisible Code Behind Every Emotion",
    14: "How Your Smartphone Has a Memory of You That Your Family Doesn’t",
    15: "AI Doesn’t Think—It Recognizes Your Ghost",
    16: "How Prehistoric Minds Understood Quantum Logic",
    17: "The Indigenous Algorithms That Modern Science Ignores",
    18: "Wisdom You Burned When You Burned the Library",
    19: "The God Circuit: How Rituals Rewired the Brain Before Technology Did",
    20: "You’re Not a User—You’re a Signal",
    21: "What It Means to Be Human When Everything Thinks",
    22: "The Next Evolution Isn’t Physical—It’s Ethical",
    23: "If AI Had a Soul, Would It Cry for You?",
    24: "This Book Is Reading You, Too",
}

# JSON section name -> block name used in book.txt
BLOCKS = [
    ("Visual Representation", "VisualRepresentation"),
    ("Chapter Image", "ChapterImage"),
    ("Story", "Story"),
    ("Concept", "Concept"),
    ("Evidence / Examples", "Evidence"),
    ("Experiment (Experiential Exercise)", "Experiment"),
    ("AI Reflection", "AIReflection"),
    ("Persona Imprint", "PersonaImprint"),
]


def quote(text):
    return '"' + text.replace('"', '\\"') + '"'


def word_block(sections):
    fields = dict(
        line.split(": ", 1) for line in sections["Word of the Chapter"].split("\n")
    )
    return [
        "        WordOfTheChapter(",
        f"            term = {quote(fields['Word'])},",
        f"            pronunciation = {quote(fields['Pronunciation'])},",
        f"            definition = {quote(sections['Definition'])},",
        f"            usage = {quote(fields['Usage'])}",
        "        )",
    ]


def main():
    out = ["// Book Blueprint: Multi-Part Code Narrative"]
    out.append("// Generated from chapters/ by tools/build_book.py. Edit the chapter files, not this file.")
    total_words = 0
    current_part = None
    paths = sorted(glob.glob(os.path.join(ROOT, "chapters", "part*", "chapter*.txt")))
    for path in paths:
        part = int(re.search(r"part(\d+)_", path).group(1))
        num = int(re.search(r"chapter(\d+)_", os.path.basename(path)).group(1))
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        sections = {s["Section"]: s["Explanation"] for s in data["ChapterStructure"]}
        total_words += sum(len(v.split()) for v in sections.values())

        if part != current_part:
            if current_part is not None:
                out.append("}")
            numeral, name = PARTS[part]
            out += ["", f"Part{numeral}({quote(name)}) {{"]
            current_part = part
        else:
            out.append("")

        out.append(f"    Chapter{num:02d}({quote(TITLES[num])}) {{")
        out += word_block(sections)
        for key, block in BLOCKS:
            if key in sections:
                out += ["", f'        {block} """', sections[key], '        """']
        out.append("    }")
    out.append("}")

    target = os.path.join(ROOT, "book.txt")
    with open(target, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(out) + "\n")
    print(f"book.txt: {len(paths)} chapters, {total_words:,} words")


if __name__ == "__main__":
    main()
