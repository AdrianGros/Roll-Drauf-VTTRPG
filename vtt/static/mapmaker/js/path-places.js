// Document-local path/place relations and atomic removal plans. No resolver or remote IDs.
export const PLACE_RELATION_LIMIT = 16;
export const placeLabels = doc => doc.layers.filter(layer=>layer.kind==='labels').flatMap(layer=>layer.items).filter(item=>item.place);

export function planPlaceRemoval(doc, ids) {
    const removed = new Set(ids);
    if (!removed.size) return [];
    return doc.layers.filter(layer=>layer.kind==='paths').flatMap(layer=>layer.items
        .filter(item=>item.places?.some(id=>removed.has(id)))
        .map(item=>({layer,item,before:item.places.slice(),after:item.places.filter(id=>!removed.has(id))})));
}

export function applyPlaceChanges(changes, side) {
    for (const {item,...change} of changes) {
        const values=change[side];
        if (values.length) item.places=values.slice();
        else delete item.places;
    }
}

export const placeChangeLayers = changes => [...new Set(changes.map(change=>change.layer))];
export const placeChangeBytes = changes => changes.reduce((bytes,c)=>bytes+128+48*(c.before.length+c.after.length),0);
