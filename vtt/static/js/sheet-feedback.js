globalThis.VTTUi ||= (source,parameters={}) => globalThis.VTTI18n?.literal(source,parameters) ?? source.replace(/\{([a-zA-Z0-9_]+)\}/g,(m,k)=>Object.prototype.hasOwnProperty.call(parameters,k)?String(parameters[k]):m);
globalThis.VTTUiHTML ||= source => globalThis.VTTUi(source).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
/* Compose the existing SRD sheet into a compact play surface. Permissions,
 * inventory writes and rolls remain in their existing server-authorized paths.
 * FV01: module text is bound to its authored source and follows the rules language in place;
 * canonical names resolve by identity; stored and user text stays literal. The theme/unit
 * settings are site chrome and keep the site language. */
(function () {
    'use strict';
    // Authored sources; the tab buttons are bound leaves and switch without a re-render.
    const TABS = [['play', "Spielen"], ['spells', "Zauber"], ['inventory', "Inventar"], ['features', "Merkmale"], ['manage', "Verwaltung"]];
    const COIN_ORDER = ['PM', 'GM', 'EM', 'SM', 'KM'];
    let characterId = null;
    let activeTab = 'play';
    let revealSection = () => {};
    let applyDisplay = () => {};
    let preferences = {};
    try { preferences = JSON.parse(localStorage.getItem('vtt.sheet.display.v1') || '{}') || {}; } catch (_) { /* optional storage */ }
    if (typeof preferences !== 'object' || Array.isArray(preferences)) preferences = {};

    const rules = () => window.VTTI18n?.module?.() || null;
    const rulesLocale = () => (rules()?.locale() === 'en' ? 'en' : 'de');
    function el(tag, className, text) {
        const node = document.createElement(tag);
        if (className) node.className = className;
        if (text !== undefined) node.textContent = text;
        return node;
    }
    // A bound leaf (authored source) when the module API exists; otherwise the one-shot text.
    function bound(node, source, params = {}) {
        const api = rules();
        if (api?.setText) { api.clear(node, 'text'); return api.setText(node, source, params); }
        node.textContent = globalThis.VTTUi(source, params);
        return node;
    }
    // A new inline label whose references keep their own language parts.
    function label(source, params = {}, tag = 'span') {
        const api = rules();
        if (api?.label) return api.label(source, params, tag);
        return el(tag, '', globalThis.VTTUi(source, Object.fromEntries(Object.entries(params).map(([k, v]) => [k, typeof v === 'object' && v ? (v.fallback ?? v.ui ?? '') : v]))));
    }
    function boundAttr(node, attribute, source, params = {}) {
        const api = rules();
        if (api?.setAttr) return api.setAttr(node, attribute, source, params);
        node.setAttribute(attribute, globalThis.VTTUi(source, params));
        return node;
    }
    const nameRef = (reference) => label('{name}', { name: reference });
    // Display text of a canonical reference in the current rules state (for build-time sort/search).
    function displayText(reference) {
        try {
            const value = window.SrdRulesDisplay?.resolve?.(reference);
            if (value && typeof value.text === 'string' && value.text) return value.text;
        } catch (_) { /* fallback below */ }
        return String(reference.fallback ?? '');
    }
    function savePreferences() {
        try { localStorage.setItem('vtt.sheet.display.v1', JSON.stringify(preferences)); } catch (_) { /* display still works */ }
    }
    // Settings chrome: the label and option texts are given already resolved in the site language.
    function select(text, id, options, value, change) {
        const wrap = el('label', 'sf-preference', text);
        const field = el('select');
        field.id = id;
        for (const [key, optionText] of options) {
            const option = el('option', '', optionText);
            option.value = key;
            field.append(option);
        }
        field.value = value;
        field.addEventListener('change', () => change(field.value));
        wrap.append(field);
        return wrap;
    }
    // Module select: the label's text span and each option are bound; values stay explicit.
    function ruleSelect(source, id, options, value, change) {
        const wrap = el('label', 'sf-preference');
        wrap.append(bound(el('span'), source));
        const field = el('select');
        field.id = id;
        for (const [key, optionSource, params] of options) {
            const option = el('option');
            option.value = key;
            field.append(bound(option, optionSource, params || {}));
        }
        field.value = value;
        field.addEventListener('change', () => change(field.value));
        wrap.append(field);
        return wrap;
    }
    function portraits(character) {
        const wrap = el('div', 'sf-portraits');
        for (const [key, source] of [['avatar_url', "Avatar"], ['token_url', "Token"]]) {
            if (character[key]) {
                const image = el('img', 'sf-portrait');
                image.src = window.SheetIdentityMedia?.url(character, key.replace('_url', '')) || character[key];
                boundAttr(image, 'alt', "{label} von {name}", { label: { ui: source }, name: character.name || '' });
                image.width = image.height = 56;
                wrap.append(image);
            } else {
                wrap.append(bound(el('span', 'sf-portrait sf-portrait-empty'), source));
            }
        }
        return wrap;
    }
    function classIndex(data) {
        return new Map((data.classes || []).map((entry) => [entry.classKey, entry]));
    }
    function classNode(classes, key) {
        const entry = classes.get(key);
        if (entry && !entry.homebrew && entry.id) return nameRef({ rule: entry.id, fallback: entry.name || key });
        return el('span', '', String(entry?.name || key));
    }
    function spellPanel(detail, data) {
        const box = el('div');
        box.append(bound(el('h3', 'srd-sheet-subtitle'), "Zauberwirken"));
        const filter = el('div', 'sf-spell-filter');
        const rows = [];
        const classes = classIndex(data);
        const memberships = new Map();
        const lists = { cantrips: "Zaubertrick", spellbook: "Zauberbuch", known: "Bekannt", prepared: "Vorbereitet" };
        for (const [key, entries] of Object.entries(detail.srd?.state?.spells || {})) {
            for (const [list, ids] of Object.entries(entries || {})) {
                if (!lists[list] || !Array.isArray(ids)) continue;
                for (const id of ids) {
                    const record = memberships.get(id) || [];
                    record.push([key, list]);
                    memberships.set(id, record);
                }
            }
        }
        const casting = detail.evaluation?.spellcasting || {};
        for (const [key, info] of Object.entries(casting.classes || {})) {
            const entry = classes.get(key);
            const name = entry && !entry.homebrew && entry.id ? { rule: entry.id, fallback: entry.name || key } : String(entry?.name || key);
            box.append(label("{p0}: Zauber-SG {p1} · Zauberangriff {p2}{p3}",
                { p0: name, p1: String(info.saveDc), p2: info.attackBonus >= 0 ? '+' : '', p3: String(info.attackBonus) }, 'p'));
            box.lastChild.className = 'sf-caster';
        }
        const slots = (casting.slots || []).flatMap((count, index) => (count ? [["Grad {grade}: {count}", { grade: String(index + 1), count: String(count) }]] : []));
        if (casting.pact) slots.push(["Paktmagie: {slots} Plätze · Grad {grade}", { slots: String(casting.pact.slots), grade: String(casting.pact.grade) }]);
        if (slots.length) {
            const line = el('p', 'sf-caster');
            line.append(label("Zauberplätze"));
            for (const [source, params] of slots) line.append(document.createTextNode(' · '), label(source, params));
            box.append(line);
        }
        const grades = [...new Set([...memberships.keys()].map((id) => data.spells[id]?.level).filter(Number.isInteger))].sort((a, b) => a - b);
        let grade = '';
        const search = el('input');
        search.type = 'search';
        search.id = 'sfSpellSearch';
        boundAttr(search, 'placeholder', "Zauber suchen");
        const searchLabel = el('label', 'sf-preference');
        searchLabel.append(bound(el('span'), "Suche"), search);
        const count = el('p', 'sf-count');
        count.setAttribute('role', 'status');
        // Matches the displayed name (current rules language) or the canonical German name.
        const apply = () => {
            const locale = rulesLocale();
            const term = search.value.trim().toLocaleLowerCase(locale);
            for (const row of rows) {
                const shown = row.nameNode.textContent.toLocaleLowerCase(locale);
                row.node.hidden = !((grade === '' || String(row.grade) === grade) && (shown.includes(term) || row.canonical.includes(term)));
            }
            bound(count, "{p0} von {p1} Zaubern", { p0: { number: rows.filter((row) => !row.node.hidden).length }, p1: { number: rows.length } });
        };
        filter.append(searchLabel, ruleSelect("Zaubergrad", 'sfSpellGrade',
            [['', "Alle Grade"], ...grades.map((g) => (g === 0 ? [String(g), "Zaubertricks"] : [String(g), "{grade}. Grad", { grade: String(g) }]))],
            '', (value) => { grade = value; apply(); }));
        search.addEventListener('input', apply);
        box.append(filter, count);
        const list = el('div', 'sf-spell-list');
        const locale = rulesLocale();
        const spellRef = (id) => (data.spells[id] ? { rule: String(id), fallback: data.spells[id].name || id } : null);
        const sortName = (id) => { const reference = spellRef(id); return reference ? displayText(reference) : String(id); };
        // The collation follows the rules language at build time; a live switch never reorders nodes.
        for (const [id, groups] of [...memberships].sort(([a], [b]) => (data.spells[a]?.level || 0) - (data.spells[b]?.level || 0)
            || sortName(a).localeCompare(sortName(b), locale))) {
            const spell = data.spells[id];
            const card = el('article', 'sf-spell-card');
            const reference = spellRef(id);
            const nameNode = reference ? bound(el('strong'), '{name}', { name: reference }) : el('strong', '', String(id));
            const level = el('small');
            level.append(spell?.level === 0 ? label("Zaubertrick") : label("{grade}. Grad", { grade: String(spell?.level ?? '?') }));
            if (spell?.ritual) level.append(document.createTextNode(' · '), label("Ritual"));
            const memberOf = el('small');
            groups.forEach(([key, list], index) => {
                if (index) memberOf.append(document.createTextNode(' · '));
                memberOf.append(classNode(classes, key), document.createTextNode(' · '), label(lists[list]));
            });
            card.append(nameNode, level, memberOf);
            rows.push({ node: card, grade: spell?.level, nameNode, canonical: String(spell?.name || id).toLocaleLowerCase('de') });
            list.append(card);
        }
        if (!rows.length) list.append(bound(el('p', 'sheet-empty'), "Dieser Charakter hat keine eingetragenen Zauber."));
        box.append(list);
        apply();
        return box;
    }

    // Tab grouping by the semantic data-sheet-group markers; the visible text is only a legacy fallback.
    function groupOf(node) {
        const marker = node.dataset?.sheetGroup;
        if (marker) return marker;
        if (!node.classList.contains('srd-sheet-subtitle')) return null;
        if (node.textContent === globalThis.VTTUi("Zauberwirken")) return 'spellcasting';
        if (node.textContent === globalThis.VTTUi("Talente")) return 'feats';
        return null;
    }

    function compose(character, detail, data, nodes) {
        if (characterId !== character.id) { characterId = character.id; activeTab = 'play'; }
        const header = el('div', 'sf-heading');
        const identity = el('div');
        identity.append(el('h3', '', character.name));
        // A stored class text is literal; otherwise the evaluated classes are named by identity.
        if (character.class) {
            identity.append(label("{p0} · Stufe {p1}", { p0: String(character.class), p1: String(detail.evaluation?.level ?? character.level) }, 'p'));
        } else {
            const classes = classIndex(data);
            const line = el('p');
            (detail.evaluation?.classes || []).forEach((entry, index) => {
                if (index) line.append(document.createTextNode(' / '));
                line.append(classes.has(entry.classKey) ? classNode(classes, entry.classKey) : el('span', '', String(entry.name ?? '')));
            });
            line.append(label(" · Stufe {level}", { level: String(detail.evaluation?.level ?? character.level) }));
            identity.append(line);
        }
        const money = bound(el('p', 'sf-wallet'), "Münzen werden geladen …");
        money.id = 'sfWallet';
        money.setAttribute('role', 'status');
        const loadout = el('p', 'sf-loadout');
        loadout.id = 'sfLoadout';
        identity.append(money, loadout);
        header.append(portraits(character), identity);

        // Settings chrome nested in the module: site language (VTTUi), opted out of the rules scope.
        const controls = el('div', 'sf-controls');
        controls.setAttribute('data-site-locale-scope', '');
        const theme = window.VTTDisplay?.get().theme || (preferences.theme === 'night' ? 'night' : 'paper');
        document.body.dataset.sheetTheme = theme;
        controls.append(select(globalThis.VTTUi("Darstellung"), 'sfTheme', [['paper', globalThis.VTTUi("Pergament")], ['night', globalThis.VTTUi("Nacht")]], theme, (value) => {
            document.body.dataset.sheetTheme = value; preferences.theme = value; savePreferences(); window.VTTDisplay?.update({theme:value});
        }));
        const tablist = el('div', 'sf-tabs');
        tablist.setAttribute('role', 'tablist');
        boundAttr(tablist, 'aria-label', "Charakterbogenbereiche");
        const panels = new Map();
        const buttons = new Map();
        const show = (key, focus = false) => {
            activeTab = key;
            for (const [id, panel] of panels) {
                const on = id === key;
                panel.hidden = !on;
                buttons.get(id).setAttribute('aria-selected', String(on));
                buttons.get(id).tabIndex = on ? 0 : -1;
            }
            if (focus) buttons.get(key).focus();
        };
        for (const [key, source] of TABS) {
            const button = bound(el('button', 'sf-tab'), source);
            button.type = 'button'; button.id = `sfTab-${key}`;
            button.setAttribute('role', 'tab'); button.setAttribute('aria-controls', `sfPanel-${key}`);
            button.addEventListener('click', () => show(key));
            button.addEventListener('keydown', (event) => {
                const index = TABS.findIndex(([id]) => id === key);
                const next = { ArrowRight: (index + 1) % TABS.length, ArrowLeft: (index + TABS.length - 1) % TABS.length, Home: 0, End: TABS.length - 1 }[event.key];
                if (next !== undefined) { event.preventDefault(); show(TABS[next][0], true); }
            });
            const panel = el('section', 'sf-panel'); panel.id = `sfPanel-${key}`;
            panel.setAttribute('role', 'tabpanel'); panel.setAttribute('aria-labelledby', button.id); panel.tabIndex = 0;
            buttons.set(key, button); panels.set(key, panel); tablist.append(button);
        }
        let group = 'play';
        const rollbar = nodes[0];
        for (const node of nodes) {
            if (node === rollbar) continue;
            if (node.id === 'srdSpeciesOrigin') { panels.get('features').append(node); continue; }
            const marker = groupOf(node);
            if (marker === 'spellcasting') { group = 'discard-spells'; continue; }
            if (marker === 'feats') group = 'features';
            if (node.id === 'srdProgression' || node.id === 'srdManage' || node.classList.contains('srd-sheet-note') || node.classList.contains('srd-sheet-link')) group = 'manage';
            if (node.id === 'srdInventory') group = 'inventory';
            if (group !== 'discard-spells') panels.get(group).append(node);
        }
        panels.get('spells').append(spellPanel(detail, data));
        // Identity uploads stay in the actual top-of-sheet pane, above the stats.
        const identityGrid = document.getElementById('sheetIdentityGrid');
        for (const id of ['dndExportSection']) {
            const node = document.getElementById(id);
            if (node) panels.get('manage').append(node);
        }
        // Owner-only shortcut to the existing avatar/token controls in the management tab.
        // The server projection decides; the upload/replace/remove endpoints re-check ownership.
        if (character.permissions?.editIdentity === true && identityGrid) {
            const images = bound(el('button', 'sf-tab sf-images-action'), "Bilder verwalten");
            images.type = 'button'; images.id = 'sfManageImages';
            images.addEventListener('click', () => {
                const grid = identityGrid;
                const target = grid?.querySelector('button:not([disabled])') || grid;
                if (target === grid) grid.tabIndex = -1;
                target?.focus({preventScroll: true});
                grid?.scrollIntoView({ block: 'center' });
            });
            identity.append(images);
        }
        revealSection = (id) => {
            const target = document.getElementById(id);
            for (const [key, panel] of panels) {
                if (target && panel.contains(target)) { show(key); break; }
            }
        };
        const unit = window.VTTDisplay?.get().unit || (preferences.unit === 'ft' ? 'ft' : 'm');
        const updateDistance = (value) => {
            const meters = detail.evaluation?.speedMeters;
            if (typeof meters !== 'number') return;
            // The movement stat carries a semantic marker; the localized label is
            // only a fallback for an older composition without that marker.
            const movement = rules()?.literal("Bewegung") ?? globalThis.VTTUi("Bewegung");
            for (const cell of panels.get('play').querySelectorAll('.srd-sheet-cell')) {
                const isSpeed = cell.dataset.sheetStat === 'speed'
                    || (!cell.dataset.sheetStat && cell.querySelector('.srd-sheet-label')?.textContent === movement);
                if (!isSpeed) continue;
                // Digits follow the rules language; the unit keeps the display preference.
                cell.querySelector('.srd-sheet-value').textContent = `${(value === 'ft' ? Math.round(meters / 0.3 * 100) / 100 : meters).toLocaleString(rulesLocale() === 'en' ? 'en-US' : 'de-DE')} ${value}`;
            }
        };
        controls.append(select(globalThis.VTTUi("Entfernungen"), 'sfUnits', [['m', globalThis.VTTUi("Meter")], ['ft', globalThis.VTTUi("Feet")]], unit, (value) => { preferences.unit = value; savePreferences(); updateDistance(value); window.VTTDisplay?.update({unit:value}); }));
        updateDistance(unit);
        show(activeTab);
        applyDisplay = (value) => {document.body.dataset.sheetTheme=value.theme;updateDistance(value.unit);};
        const layout=el('div','sf-layout'),main=el('div','sf-main-column'),aside=el('aside','sf-sticky-portrait');
        aside.setAttribute('aria-hidden','true');aside.append(portraits(character),el('p','',character.name));
        main.append(header,controls,rollbar,tablist,...panels.values());layout.append(main,aside);
        return [layout];
    }
    function updateInventory(payload) {
        const money = document.getElementById('sfWallet');
        if (!money || !payload?.coins) return;
        // Coin abbreviations by canonical code (GP… in English rules); amounts in the rules language.
        rules()?.clear(money, 'text');
        money.replaceChildren();
        COIN_ORDER.forEach((code, index) => {
            if (index) money.append(document.createTextNode(' · '));
            money.append(label("{amount} {coin}", { amount: { number: Number(payload.coins[code]) || 0, max: 0 }, coin: { abbr: ['coins', code], fallback: code } }));
        });
        if (!payload.seeded) money.append(label(" · Startausrüstung noch nicht übernommen"));
        const loadout = document.getElementById('sfLoadout');
        if (loadout) {
            // Stored item names stay literal (never replaced by a canonical name).
            const names = (payload.items || []).filter((item) => item.equipped).map((item) => String(item.name ?? ''));
            if (names.length) {
                bound(loadout, "Angelegt: {p0}{p1}", { p0: names.slice(0, 4).join(' · '),
                    p1: names.length > 4 ? { ui: " · +{count} im Inventar", params: { count: String(names.length - 4) } } : '' });
            } else {
                bound(loadout, "Keine Ausrüstung angelegt");
            }
        }
    }
    window.SheetFeedback = { compose, updateInventory, applyDisplay: (value) => applyDisplay(value), reveal: (id) => revealSection(id) };
})();
