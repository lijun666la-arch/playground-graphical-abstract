"""Neutralize Matplotlib's exact external SVG declaration without loading a DTD."""
import re

SVG_DECLARATION = re.compile(
    rb'<!DOCTYPE svg PUBLIC\s+"-//W3C//DTD SVG 1\.1//EN"\s+'
    rb'"http://www\.w3\.org/Graphics/SVG/1\.1/DTD/svg11\.dtd">'
)
PROLOGUE = re.compile(rb'(?:\xef\xbb\xbf)?\s*(?:<\?xml\s[^?]*\?>\s*)?')
ACTIVE_DECLARATION = re.compile(rb'<!DOCTYPE|<!ENTITY|<\?xml-stylesheet', re.IGNORECASE)


def static_xml(raw):
    """Check UTF-8 and return a parse-only copy with stable byte offsets."""
    raw.decode("utf-8")
    start = PROLOGUE.match(raw).end()
    if declaration := SVG_DECLARATION.match(raw, start):
        blank = re.sub(rb"[^\r\n]", b" ", declaration.group())
        raw = raw[:start] + blank + raw[declaration.end():]
    if ACTIVE_DECLARATION.search(raw):
        raise ValueError("Render static SVG without custom DTDs, entities or external stylesheets")
    return raw
