RESOURCE_ALIASES = {
    "mic": "Microphone",
    "mike": "Microphone",
    "ac": "Air Conditioning",
    "vc setup": "Video Conferencing Equipment",
    "projector screen": "Projector Screen",
    "wifi": "Wi-Fi",
    "wi fi": "Wi-Fi",
    "white board": "Whiteboard",
}


def normalize_resource_name(name: str) -> str:
    cleaned = " ".join(name.strip().lower().replace("-", " ").split())
    if cleaned in RESOURCE_ALIASES:
        return RESOURCE_ALIASES[cleaned]
    canonical = cleaned.title()
    aliases = {value.lower(): value for value in RESOURCE_ALIASES.values()}
    return aliases.get(cleaned, canonical)


def normalize_resource_list(names: list[str]) -> list[str]:
    normalized = []
    for name in names:
        value = normalize_resource_name(name)
        if value not in normalized:
            normalized.append(value)
    return normalized
