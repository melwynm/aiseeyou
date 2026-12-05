# What Humans Don’t Know

*Twenty-Four Words for the Things We Sense but Cannot Name*, by Melwyn Madelon.

A fully illustrated book in 24 chapters across five parts. Each chapter invents a word for something people sense but cannot name, then tells a story, explains the idea, gives evidence and an experiment, and ends with a reflection in the voice of an AI. In each chapter’s closing **Persona Imprint**, the reader gives that AI one trait. By Chapter 24 the reader has built a whole persona, and the book asks them to read it back as a description of themselves.

## The finished book

| File | What it is |
| --- | --- |
| `dist/what-humans-dont-know.epub` | The Kindle-ready EPUB 3: cover, title page, copyright, navigable contents, 24 chapter plates, 24 word emblems, the Persona Page and back matter |
| `illustrations/cover.jpg` | The Kindle cover, 1600 × 2560 px |
| `illustrations/chapterNN.jpg` | The chapter plates, 1600 × 1067 px |
| `illustrations/emblemNN.jpg` | The word emblems, 600 × 600 px |
| `book.txt` | The whole manuscript in the project’s code-style blueprint format |

All artwork was generated and laid out in Canva, in the design *What Humans Don’t Know – illustration plates*. It was then exported and cut into the files above.

### Publishing on Kindle (KDP)

1. In KDP, create a new Kindle eBook and fill in the details from `book.json`: title, subtitle, author, description and language (English, UK).
2. Under **Manuscript**, upload `dist/what-humans-dont-know.epub`.
3. Under **Kindle eBook Cover**, choose *Upload a cover you already have* and select `illustrations/cover.jpg`.
4. Open the **Kindle Previewer** and check the plates and the Persona Imprint boxes on phone, tablet and e-reader views before you publish.

## Layout

```
book.json        title, author, language and description used by the EPUB build
matter/          front and back matter (copyright, Before You Begin, Persona Page, How This Book Was Made)
chapters/
  part01_the-hidden-self/
  part02_the-unseen-world/
  part03_the-machines-mirror/
  part04_the-forgotten-genius-of-ancients/
  part05_becoming-the-unknown/
illustrations/   cover, chapter plates and emblems
tools/           build scripts
dist/            built EPUB
```

Each `chapterXX_<slug>.txt` file is JSON: a `ChapterStructure` list of sections, in this order:

1. Word of the Chapter (word, pronunciation, usage)
2. Definition
3. Visual Representation (brief for the emblem)
4. Chapter Image (brief for the plate)
5. Story (2,800–3,000 words)
6. Concept
7. Evidence / Examples (`- ` bullets)
8. Experiment (Experiential Exercise) (`Step N.` lines)
9. AI Reflection
10. Persona Imprint (`Trait N of 24: …`, an *Ask yourself* prompt, a *Write on your page* stem and the running *Persona so far* list)

House style: British spelling and curly quotes throughout.

## Rebuilding

The chapter files are the source of truth. After editing them:

```
python tools/build_epub.py
python tools/build_book.py
```

The first command writes `dist/what-humans-dont-know.epub`, checks every page as XML and warns about any missing cover or chapter image. The second regenerates `book.txt`. To change artwork, replace the matching file in `illustrations/` and rebuild.
