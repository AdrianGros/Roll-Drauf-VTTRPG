// Shared native line kinds and transient drawing presets. No asset or document ownership.
export const PATH_STYLE = "path-style";
export const PATH_MATERIALS = Object.freeze({
    road: { label: "Weg", unnamed: "Weg ohne Namen", draw: "Weg zeichnen", inner: "#ab8759", casing: "#4d3527", extra: 4 },
    river: { label: "Fluss", unnamed: "Fluss ohne Namen", draw: "Fluss zeichnen", inner: "#5d93a0", casing: "#294d5b", extra: 3 },
    trail: { label: "Pfad", unnamed: "Pfad ohne Namen", draw: "Pfad zeichnen", inner: "#9c8057", casing: "#4d412d", extra: 2 },
    border: { label: "Grenze", unnamed: "Grenze ohne Namen", draw: "Grenze zeichnen", inner: "#7c3d3d", casing: null, extra: 0 },
});
export const PATH_PRESETS = Object.freeze({
    road: { label: "Straße", material: "road", width: 14 },
    field: { label: "Feldweg", material: "trail", width: 10, color: "#9c8057" },
    forest: { label: "Waldweg", material: "trail", width: 8, dash: "dashed", color: "#687747" },
    river: { label: "Fluss", material: "river", width: 16 },
    border: { label: "Grenze", material: "border", width: 6, dash: "dashed" },
});
export function pathName(material, key = "label") {
    const source = (PATH_MATERIALS[material] || PATH_MATERIALS.road)[key];
    return globalThis.VTTUi ? globalThis.VTTUi(source) : source;
}
export function pathStyleFields(item) {
    return { ...(Object.hasOwn(item, "dash") ? { dash: item.dash } : {}),
        ...(Object.hasOwn(item, "color") ? { color: item.color } : {}) };
}
export function usesPathStyle(item) {
    return ["trail", "border"].includes(item.material) || Object.hasOwn(item, "dash") || Object.hasOwn(item, "color");
}
export function pathCasing(color) {
    return "#" + [1, 3, 5].map(i => Math.round(parseInt(color.slice(i, i + 2), 16) * 0.55).toString(16).padStart(2, "0")).join("");
}
