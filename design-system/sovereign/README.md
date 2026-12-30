# Sovereign native appearance system

Builder-UPT uses native desktop controls only. Browser-specific style adapters
are intentionally not shipped in this repository.

- `sovereign.tokens.json`: semantic appearance tokens.
- `sovereign.qss`: native Qt Widgets stylesheet for Qt host integrations.
- `sovereign_tk.py`: Tk/ttk theme adapter used by
  `builder_upt.desktop`.

The native Tk adapter is imported by the desktop application from this
directory and applied to the existing widget tree. Product-specific widget
styles remain in `builder_upt/desktop.py`.

## Visual contract

Cobalt and amber accents, dark graphite surfaces, readable typography,
semantic status colors, visible keyboard focus, consistent control density,
and accessible disabled/selection states.

No HTML, CSS, JavaScript, WebView or browser runtime is part of the Builder-UPT
application.
