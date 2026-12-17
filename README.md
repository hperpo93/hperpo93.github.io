# Hipolito Perpo

My personal blog: **[hperpo93.github.io](https://hperpo93.github.io)**

This is where I write about my journey as a:

- **Worker**, figuring it out like everybody else
- **Sysadmin**, who has restarted things and hoped
- **DevOps person**, automating a five-minute job for three days
- **Frustrated dev**, because it worked on my machine
- **Vibecoder**, arguing with an AI and sometimes losing

Plus whatever random thoughts don't fit anywhere else.

No schedule and no big lessons promised. Just what I'm working on, what broke, and what I learned from it.

## Start here

- [Every Morning, It Had Never Met Me](https://hperpo93.github.io/why-i-built-pol/): why I built a notebook for my AI agent
- [The Tao of pol](https://hperpo93.github.io/the-tao-of-pol/): the principles that came out of it

## How it works

Plain Markdown, built by GitHub Pages. Each post is a file in `_posts/`, named `YYYY-MM-DD-name.md`. Pushing to `main` publishes it.

A series is one entry in `_data/series.yml` (title, address, one line about it) and one page using `layout: series` for its introduction, like `pol.md`. A post joins it with `series: <name>` and `part: N` at the top. That adds the "Part N of M" label, the links to the previous and next part, its place on the series page, and a small tag next to it on the Writing page. The Writing page lists the series at the top, then every post, newest first, whatever the topic.

For a diagram, use a ```` ```mermaid ```` code block in any post, note or skill. It is drawn in the browser by Mermaid (pinned in `_includes/mermaid.html`), which loads only on pages that have a diagram and follows the reader's light or dark mode. Without JavaScript the diagram's text shows instead.

Short notes go in `_notes/` and skills in `_skills/`, one file each, with a `title`, `date` and `description`. They show up under Notes and Skills.

After adding a post, run `python3 _tools/banners.py`. It makes the banner that Facebook and LinkedIn show when the link is shared.
