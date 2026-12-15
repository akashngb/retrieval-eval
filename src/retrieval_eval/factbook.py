"""CIA World Factbook corpus: download pinned country JSON and render it as Markdown.

Source: https://github.com/factbook/factbook.json (public domain US government work),
pinned to one commit so the corpus is reproducible.
"""

from __future__ import annotations

import html
import json
import random
import re
import time
import urllib.request
from pathlib import Path
from typing import Any

from retrieval_eval.schema import Document

FACTBOOK_COMMIT = "144d6977b2b01ac1cbd220de754c0a005616760b"
RAW_URL = "https://raw.githubusercontent.com/factbook/factbook.json/{commit}/{region}/{code}.json"

SECTIONS = (
    "Introduction",
    "Geography",
    "People and Society",
    "Government",
    "Economy",
    "Communications",
)

# Sovereign states with a capital and a population estimate in the pinned snapshot:
# (region folder, GEC code, display name). Dependent territories are excluded.
COUNTRIES: tuple[tuple[str, str, str], ...] = (
    ("africa", "ag", "Algeria"),
    ("africa", "ao", "Angola"),
    ("africa", "bc", "Botswana"),
    ("africa", "bn", "Benin"),
    ("africa", "by", "Burundi"),
    ("africa", "cd", "Chad"),
    ("africa", "cf", "Republic of the Congo"),
    ("africa", "cg", "Democratic Republic of the Congo"),
    ("africa", "cm", "Cameroon"),
    ("africa", "cn", "Comoros"),
    ("africa", "ct", "Central African Republic"),
    ("africa", "cv", "Cabo Verde"),
    ("africa", "dj", "Djibouti"),
    ("africa", "eg", "Egypt"),
    ("africa", "ek", "Equatorial Guinea"),
    ("africa", "er", "Eritrea"),
    ("africa", "et", "Ethiopia"),
    ("africa", "ga", "The Gambia"),
    ("africa", "gb", "Gabon"),
    ("africa", "gh", "Ghana"),
    ("africa", "gv", "Guinea"),
    ("africa", "iv", "Cote d'Ivoire"),
    ("africa", "ke", "Kenya"),
    ("africa", "li", "Liberia"),
    ("africa", "lt", "Lesotho"),
    ("africa", "ly", "Libya"),
    ("africa", "ma", "Madagascar"),
    ("africa", "mi", "Malawi"),
    ("africa", "ml", "Mali"),
    ("africa", "mo", "Morocco"),
    ("africa", "mp", "Mauritius"),
    ("africa", "mr", "Mauritania"),
    ("africa", "mz", "Mozambique"),
    ("africa", "ng", "Niger"),
    ("africa", "ni", "Nigeria"),
    ("africa", "od", "South Sudan"),
    ("africa", "pu", "Guinea-Bissau"),
    ("africa", "rw", "Rwanda"),
    ("africa", "se", "Seychelles"),
    ("africa", "sf", "South Africa"),
    ("africa", "sg", "Senegal"),
    ("africa", "sl", "Sierra Leone"),
    ("africa", "so", "Somalia"),
    ("africa", "su", "Sudan"),
    ("africa", "to", "Togo"),
    ("africa", "tp", "Sao Tome and Principe"),
    ("africa", "ts", "Tunisia"),
    ("africa", "tz", "Tanzania"),
    ("africa", "ug", "Uganda"),
    ("africa", "uv", "Burkina Faso"),
    ("africa", "wa", "Namibia"),
    ("africa", "wz", "Eswatini"),
    ("africa", "za", "Zambia"),
    ("africa", "zi", "Zimbabwe"),
    ("australia-oceania", "as", "Australia"),
    ("australia-oceania", "bp", "Solomon Islands"),
    ("australia-oceania", "fj", "Fiji"),
    ("australia-oceania", "fm", "Micronesia"),
    ("australia-oceania", "kr", "Kiribati"),
    ("australia-oceania", "nh", "Vanuatu"),
    ("australia-oceania", "nz", "New Zealand"),
    ("australia-oceania", "ps", "Palau"),
    ("australia-oceania", "rm", "Marshall Islands"),
    ("australia-oceania", "tn", "Tonga"),
    ("australia-oceania", "tv", "Tuvalu"),
    ("australia-oceania", "ws", "Samoa"),
    ("central-america-n-caribbean", "ac", "Antigua and Barbuda"),
    ("central-america-n-caribbean", "bb", "Barbados"),
    ("central-america-n-caribbean", "bf", "The Bahamas"),
    ("central-america-n-caribbean", "bh", "Belize"),
    ("central-america-n-caribbean", "cs", "Costa Rica"),
    ("central-america-n-caribbean", "cu", "Cuba"),
    ("central-america-n-caribbean", "do", "Dominica"),
    ("central-america-n-caribbean", "dr", "Dominican Republic"),
    ("central-america-n-caribbean", "es", "El Salvador"),
    ("central-america-n-caribbean", "gj", "Grenada"),
    ("central-america-n-caribbean", "gt", "Guatemala"),
    ("central-america-n-caribbean", "ha", "Haiti"),
    ("central-america-n-caribbean", "ho", "Honduras"),
    ("central-america-n-caribbean", "jm", "Jamaica"),
    ("central-america-n-caribbean", "nu", "Nicaragua"),
    ("central-america-n-caribbean", "pm", "Panama"),
    ("central-america-n-caribbean", "sc", "Saint Kitts and Nevis"),
    ("central-america-n-caribbean", "st", "Saint Lucia"),
    ("central-america-n-caribbean", "td", "Trinidad and Tobago"),
    ("central-america-n-caribbean", "vc", "Saint Vincent and the Grenadines"),
    ("central-asia", "aj", "Azerbaijan"),
    ("central-asia", "am", "Armenia"),
    ("central-asia", "gg", "Georgia"),
    ("central-asia", "kg", "Kyrgyzstan"),
    ("central-asia", "kz", "Kazakhstan"),
    ("central-asia", "rs", "Russia"),
    ("central-asia", "ti", "Tajikistan"),
    ("central-asia", "tx", "Turkmenistan"),
    ("central-asia", "uz", "Uzbekistan"),
    ("east-n-southeast-asia", "bm", "Burma"),
    ("east-n-southeast-asia", "bx", "Brunei"),
    ("east-n-southeast-asia", "cb", "Cambodia"),
    ("east-n-southeast-asia", "ch", "China"),
    ("east-n-southeast-asia", "id", "Indonesia"),
    ("east-n-southeast-asia", "ja", "Japan"),
    ("east-n-southeast-asia", "kn", "North Korea"),
    ("east-n-southeast-asia", "ks", "South Korea"),
    ("east-n-southeast-asia", "la", "Laos"),
    ("east-n-southeast-asia", "mg", "Mongolia"),
    ("east-n-southeast-asia", "my", "Malaysia"),
    ("east-n-southeast-asia", "pp", "Papua New Guinea"),
    ("east-n-southeast-asia", "rp", "Philippines"),
    ("east-n-southeast-asia", "sn", "Singapore"),
    ("east-n-southeast-asia", "th", "Thailand"),
    ("east-n-southeast-asia", "tt", "Timor-Leste"),
    ("east-n-southeast-asia", "vm", "Vietnam"),
    ("europe", "al", "Albania"),
    ("europe", "an", "Andorra"),
    ("europe", "au", "Austria"),
    ("europe", "be", "Belgium"),
    ("europe", "bk", "Bosnia and Herzegovina"),
    ("europe", "bo", "Belarus"),
    ("europe", "bu", "Bulgaria"),
    ("europe", "cy", "Cyprus"),
    ("europe", "da", "Denmark"),
    ("europe", "ei", "Ireland"),
    ("europe", "en", "Estonia"),
    ("europe", "ez", "Czechia"),
    ("europe", "fi", "Finland"),
    ("europe", "fr", "France"),
    ("europe", "gm", "Germany"),
    ("europe", "gr", "Greece"),
    ("europe", "hr", "Croatia"),
    ("europe", "hu", "Hungary"),
    ("europe", "ic", "Iceland"),
    ("europe", "it", "Italy"),
    ("europe", "kv", "Kosovo"),
    ("europe", "lg", "Latvia"),
    ("europe", "lh", "Lithuania"),
    ("europe", "lo", "Slovakia"),
    ("europe", "ls", "Liechtenstein"),
    ("europe", "lu", "Luxembourg"),
    ("europe", "md", "Moldova"),
    ("europe", "mj", "Montenegro"),
    ("europe", "mk", "North Macedonia"),
    ("europe", "mn", "Monaco"),
    ("europe", "mt", "Malta"),
    ("europe", "nl", "Netherlands"),
    ("europe", "no", "Norway"),
    ("europe", "pl", "Poland"),
    ("europe", "po", "Portugal"),
    ("europe", "ri", "Serbia"),
    ("europe", "ro", "Romania"),
    ("europe", "si", "Slovenia"),
    ("europe", "sm", "San Marino"),
    ("europe", "sp", "Spain"),
    ("europe", "sw", "Sweden"),
    ("europe", "sz", "Switzerland"),
    ("europe", "uk", "United Kingdom"),
    ("europe", "up", "Ukraine"),
    ("middle-east", "ae", "United Arab Emirates"),
    ("middle-east", "ba", "Bahrain"),
    ("middle-east", "ir", "Iran"),
    ("middle-east", "is", "Israel"),
    ("middle-east", "iz", "Iraq"),
    ("middle-east", "jo", "Jordan"),
    ("middle-east", "ku", "Kuwait"),
    ("middle-east", "le", "Lebanon"),
    ("middle-east", "mu", "Oman"),
    ("middle-east", "qa", "Qatar"),
    ("middle-east", "sa", "Saudi Arabia"),
    ("middle-east", "sy", "Syria"),
    ("middle-east", "tu", "Turkey"),
    ("middle-east", "ym", "Yemen"),
    ("north-america", "ca", "Canada"),
    ("north-america", "mx", "Mexico"),
    ("north-america", "us", "United States"),
    ("south-america", "ar", "Argentina"),
    ("south-america", "bl", "Bolivia"),
    ("south-america", "br", "Brazil"),
    ("south-america", "ci", "Chile"),
    ("south-america", "co", "Colombia"),
    ("south-america", "ec", "Ecuador"),
    ("south-america", "gy", "Guyana"),
    ("south-america", "ns", "Suriname"),
    ("south-america", "pa", "Paraguay"),
    ("south-america", "pe", "Peru"),
    ("south-america", "uy", "Uruguay"),
    ("south-america", "ve", "Venezuela"),
    ("south-asia", "af", "Afghanistan"),
    ("south-asia", "bg", "Bangladesh"),
    ("south-asia", "bt", "Bhutan"),
    ("south-asia", "ce", "Sri Lanka"),
    ("south-asia", "in", "India"),
    ("south-asia", "mv", "Maldives"),
    ("south-asia", "np", "Nepal"),
    ("south-asia", "pk", "Pakistan"),
)

_TAG = re.compile(r"<[^>]+>")
_SPACE = re.compile(r"[ \t ]+")


def clean(value: str) -> str:
    """Strip HTML tags, unescape entities, and collapse whitespace."""
    text = html.unescape(_TAG.sub(" ", value)).replace(" ", " ")
    text = _SPACE.sub(" ", text)
    text = re.sub(r" ?\n ?", "\n", text)
    text = re.sub(r" ([;,:])", r"\1", text)
    text = re.sub(r" \.(?=\s|$)", ".", text)
    return text.strip()


def _field_lines(value: Any, prefix: str = "") -> list[str]:
    if isinstance(value, str):
        text = clean(value)
        if not text:
            return []
        if prefix == "note" and text.lower().startswith("note"):
            return [text]
        return [f"{prefix}: {text}" if prefix else text]
    if isinstance(value, dict):
        lines: list[str] = []
        for key, sub in value.items():
            key = clean(key)
            if key == "text":
                lines.extend(_field_lines(sub, prefix))
            else:
                lines.extend(_field_lines(sub, f"{prefix}, {key}" if prefix else key))
        return lines
    return []


def render_markdown(
    name: str, profile: dict[str, Any], sections: tuple[str, ...] = SECTIONS
) -> str:
    """Render one Factbook profile as Markdown: ``#`` country, ``##`` section, ``###`` field."""
    out = [f"# {name}", ""]
    for section in sections:
        fields = profile.get(section)
        if not isinstance(fields, dict) or not fields:
            continue
        out += [f"## {section}", ""]
        for field_name, value in fields.items():
            lines = _field_lines(value)
            if not lines:
                continue
            out.append(f"### {clean(field_name)}")
            out.extend(lines)
            out.append("")
    return "\n".join(out).rstrip() + "\n"


def fetch_profile(region: str, code: str, raw_dir: Path, commit: str = FACTBOOK_COMMIT) -> Path:
    """Return the local path of one profile, downloading it once into ``raw_dir``."""
    path = raw_dir / region / f"{code}.json"
    if path.exists():
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    url = RAW_URL.format(commit=commit, region=region, code=code)
    last_error: Exception | None = None
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=60) as resp:
                data = resp.read()
            json.loads(data)  # validate before caching
            path.write_bytes(data)
            return path
        except Exception as exc:  # network errors are retried with backoff
            last_error = exc
            time.sleep(2**attempt)
    raise RuntimeError(f"could not download {url}: {last_error}")


def split_countries(
    countries: tuple[tuple[str, str, str], ...], n_corpus: int, n_holdout: int, seed: int
) -> tuple[list[tuple[str, str, str]], list[tuple[str, str, str]]]:
    """Seeded split into corpus countries (ingested) and holdout countries (never ingested)."""
    if n_corpus + n_holdout > len(countries):
        raise ValueError(f"only {len(countries)} countries available")
    order = list(countries)
    random.Random(seed).shuffle(order)
    holdout = sorted(order[:n_holdout], key=lambda c: c[1])
    corpus = sorted(order[n_holdout : n_holdout + n_corpus], key=lambda c: c[1])
    return corpus, holdout


def load_documents(
    countries: list[tuple[str, str, str]], raw_dir: Path, commit: str = FACTBOOK_COMMIT
) -> list[Document]:
    docs = []
    for region, code, name in countries:
        path = fetch_profile(region, code, raw_dir, commit)
        profile = json.loads(path.read_text("utf-8"))
        docs.append(
            Document(
                doc_id=f"fb-{code}",
                title=name,
                text=render_markdown(name, profile),
                metadata={
                    "source": RAW_URL.format(commit=commit, region=region, code=code),
                    "commit": commit,
                    "region": region,
                    "code": code,
                    "planted": False,
                },
            )
        )
    return docs
