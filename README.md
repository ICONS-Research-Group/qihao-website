# Professor Qihao Li's Academic Website

This repository contains the source code for Professor Qihao Li's academic website. The website showcases his research work, publications, teaching experiences, and academic services.
Address: https://icons-research-group.github.io/qihao-website/
## Website Sections

- Home/About
- News
- Research
- Publications
- Projects
- Teaching
- Contact

## Technologies Used

- HTML5
- CSS3
- Font Awesome Icons
- Google Fonts (Inter)

## Local Development

To run this website locally:

1. Clone the repository
```bash
git clone https://github.com/ICONS-Research-Group/qihao-website.git
```

2. Open `index.html` (English) or `zh/index.html` (Simplified Chinese) in your web browser. No local server is required.

## Maintenance

The English HTML pages are the source for both editions. After updating a page,
add or update its Chinese strings in `tools/zh-translations.txt` and run:

```bash
python3 tools/build_zh.py
python3 tools/build_zh.py --check
```

Keep the generated `zh/` pages with the source when publishing. To find new
strings, run `python3 tools/build_zh.py --missing index.html` (replace the
filename as needed). Publication titles, authors, and venue names intentionally
remain in their original language.

The website is regularly updated with:
- Latest research developments
- New publications
- Upcoming workshops and conferences
- Teaching information
- Academic service updates

## Contact

For any queries regarding this website, please contact through the information provided on the website's contact section. 

## Google Scholar snapshots

Both homepages read `scholar-stats.json` from the site root over HTTP(S).
Without a fresh snapshot (or when opened from disk), the embedded figures remain
visible with their original update date. The public Google Scholar page can
block automated requests; the refresher uses the
[SerpApi Scholar Author API](https://serpapi.com/google-scholar-author-api).

On the hosting server, copy `tools/refresh_scholar.py` to a directory outside
the web root, such as `/opt/qihao-site/`. Set `SERPAPI_API_KEY` in a private,
mode-600 file such as `/etc/qihao-scholar.env` using shell assignment syntax.
Run the command manually once to confirm it succeeds. To refresh daily, add the
following line to the crontab of a user that can write the public snapshot:

```cron
30 3 * * * set -a; . /etc/qihao-scholar.env && /usr/bin/python3 /opt/qihao-site/refresh_scholar.py /usr/share/nginx/html/scholar-stats.json
```

Keep the credential out of Git and the web root. Preserve the generated
`scholar-stats.json` when publishing or mirroring the rest of the site.
