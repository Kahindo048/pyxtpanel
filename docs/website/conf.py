"""Sphinx configuration of the website; build it with ``python -m tools.website``."""

from pyxtpanel import __version__

project = "pyxtpanel"
author = "Frederick Kahindo"
copyright = "Frederick Kahindo. MIT licence"  # noqa: A001 - the name Sphinx reads
version = release = __version__

extensions = [
    "myst_parser",
    "sphinx.ext.autodoc",
    "sphinx.ext.autosummary",
    "sphinx.ext.napoleon",
    "sphinx.ext.mathjax",
    "sphinx.ext.viewcode",
    "sphinx_copybutton",
    "sphinx_design",
]
source_suffix = {".rst": "restructuredtext", ".md": "markdown"}
templates_path = ["_templates"]
exclude_patterns = ["conf.py", "_templates"]

myst_enable_extensions = ["colon_fence", "dollarmath"]
myst_dmath_double_inline = True  # a $$ formula inside a paragraph, as pandoc reads it for the PDF
myst_heading_anchors = 3

autosummary_generate = True
autodoc_typehints = "description"
autodoc_typehints_description_target = "documented"
autodoc_member_order = "bysource"
napoleon_google_docstring = False
napoleon_use_rtype = False

copybutton_exclude = ".linenos, .gp, .go"

html_theme = "pydata_sphinx_theme"
html_title = "pyxtpanel"
html_baseurl = "https://kahindo048.github.io/pyxtpanel/"
html_static_path = ["_static"]
html_css_files = ["custom.css"]
html_favicon = "_static/logo.svg"
html_show_sourcelink = False
html_theme_options = {
    "logo": {
        "text": "pyxtpanel",
        "image_light": "_static/logo.svg",
        "image_dark": "_static/logo.svg",
    },
    "icon_links": [
        {
            "name": "GitHub",
            "url": "https://github.com/Kahindo048/pyxtpanel",
            "icon": "fa-brands fa-github",
        },
        {
            "name": "PyPI",
            "url": "https://pypi.org/project/pyxtpanel/",
            "icon": "fa-brands fa-python",
        },
    ],
    "header_links_before_dropdown": 7,
    "navbar_persistent": ["search-button"],  # an icon: the section links fit on one line
    "show_toc_level": 1,
    "navigation_with_keys": False,
    "footer_start": ["copyright"],
    "footer_end": ["theme-version"],
}
# pages without sub-pages have no left sidebar
html_sidebars = {"index": [], "getting-started": [], "ecosystem": [], "changelog": []}
