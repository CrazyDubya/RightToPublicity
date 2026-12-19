# RightToPublicity
A repo and static page dedicated to helping people understand their rights when non consensual images are generated of them 

## Page features

- **Quick exit:** a button in the corner (or pressing Esc twice) swaps the page for a weather site. Without JavaScript it is still a plain link.
- **Privacy:** the page sends no referrer to the sites it links to, and its Content-Security-Policy allows no outside scripts, fonts or images.
- **Navigation:** a skip link, jump links to each region, visible focus outlines and 44 px tap targets.
- **Reading:** links that open a new tab show an arrow and tell screen readers so; prose lines stop at about 65 characters, and the title scales down on small screens.
- **Printing:** printed copies hide the controls and show each source's full URL.

## Checking edits

```bash
python3 tools/check_page.py
```

It confirms that the inline script still matches the hash in the CSP (and prints the new hash if not), that every new-tab link has `rel="noopener noreferrer"`, that in-page links point at real ids, and that block tags are balanced.
