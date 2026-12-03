globalThis.VTTUi ||= (source,parameters={}) => globalThis.VTTI18n?.literal(source,parameters) ?? source.replace(/\{([a-zA-Z0-9_]+)\}/g,(m,k)=>Object.prototype.hasOwnProperty.call(parameters,k)?String(parameters[k]):m);
globalThis.VTTUiHTML ||= source => globalThis.VTTUi(source).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
/* Inventory, coins, worn armor and weapon attacks of an SRD character sheet.
 * Relies on globals of character-sheet.html: auth, editable, srdCreatorData, signed, srdRollButton.
 *
 * FV01 S2 (rules language). Module text is bound to its authored source through VTTI18n.module() and
 * follows the rules language in place: a switch rewrites bound leaves/attributes only, never this panel's
 * render(), its inputs, focus, selection, option values or requests. A data change still redraws as before.
 * - Stored text (item names, variant names, costs, attack names, rarity, descriptions), imported/user
 *   text, server notes/findings/messages and package labels stay literal without a language claim,
 *   whatever itemId or custom say. Nothing is ever matched or looked up by a display string.
 * - A row with custom === false whose itemId is a canonical (non-homebrew) creator-data entry gets a
 *   separate reference line with the canonical name and catalog price, resolved by identity through
 *   SrdRulesDisplay (hash-pinned overlay). Other rows get none.
 * - Identity-backed weapon properties and physical damage types use pinned terms. Unstructured item
 *   summaries remain verbatim German fallbacks; stored/user text remains literal. */
(function () {
  'use strict';

  const own = (object, key) => !!object && Object.prototype.hasOwnProperty.call(object, key);
  const COIN_ORDER = ['PM', 'GM', 'EM', 'SM', 'KM'];
  // Authored sources; resolved in the rules language whenever they are bound.
  const KIND_LABELS = { weapon: "Waffe", armor: "Rüstung", shield: "Schild", gear: "Ausrüstung", tool: "Werkzeug", custom: "Eigener Gegenstand", magic: "Magischer Gegenstand" };
  const CHOICE_LABELS = {
    'arcane-focus': "Arkaner Fokus", 'holy-symbol': "Heiliges Symbol", 'druidic-focus': "Druidischer Fokus",
    'musical-instrument': "Musikinstrument", 'tool-choice': "Handwerkszeug oder Musikinstrument",
  };
  const ERRORS = {
    already_seeded: "Die Ausgangsausrüstung wurde bereits übernommen.",
    invalid_coins: "Ungültige Münzmenge.",
    not_enough_coins: "Du hast nicht genug Münzen dafür.",
    invalid_quantity: "Die Anzahl muss eine ganze Zahl zwischen 1 und 9999 sein.",
    invalid_name: "Gib dem Gegenstand einen Namen.",
    invalid_weight: "Das Gewicht muss zwischen 0 und 1000 kg liegen.",
    inventory_full: "Das Inventar ist voll.",
    not_wearable: "Dieser Gegenstand kann nicht angelegt werden.",
    unknown_item: "Diesen Gegenstand gibt es im Regelwerk nicht.",
    package_missing: "Wähle für Klasse und Hintergrund jeweils ein Ausrüstungspaket.",
    forbidden: "Nur die Besitzerin oder der Besitzer ändert das Inventar.",
  };
  // The known API codes of VTTI18n.error (display-preferences.js), as authored sources.
  const KNOWN_ERRORS = {
    forbidden: 'Dafür fehlt dir die Berechtigung.', not_found: 'Das wurde nicht gefunden.', 'not found': 'Das wurde nicht gefunden.',
    version_conflict: 'Der Eintrag wurde inzwischen geändert. Bitte neu laden.', 'source-changed': 'Der Eintrag wurde inzwischen geändert. Bitte neu laden.',
    table_context_required: 'Bitte über den Kampagnen-Hub erneut am Tisch Platz nehmen.', table_context_invalid: 'Bitte über den Kampagnen-Hub erneut am Tisch Platz nehmen.',
    invalid_scale: 'Maßstab: 0,01 bis 1.000.000 Meter pro Feld, höchstens vier Nachkommastellen, oder unkalibriert.',
    request_in_progress: 'Die Aktion wird noch verarbeitet. Bitte kurz warten.', action_catalog_changed: 'Die verfügbaren Aktionen haben sich geändert. Bitte neu laden.',
  };
  const GENERIC_FAILURE = 'Die Änderung ist fehlgeschlagen.';
  // Physical damage labels from srd_inventory.DAMAGE_TYPES have pinned English source terms.
  // Any other damage type stays literal.
  const GERMAN_DAMAGE_TYPES = new Set(['Hieb', 'Stich', 'Wucht']);
  const REFERENCE_KEYS = ['rule', 'term', 'abbr', 'price', 'de'];
  const SINGLE_PLACEHOLDER = /^\{[a-zA-Z0-9_]+\}$/;

  let current = null;

  const rules = () => globalThis.VTTI18n?.module?.() || null;
  const rulesLocale = () => (rules()?.locale?.() === 'en' ? 'en' : 'de');

  function hasReference(params) {
    return Object.values(params || {}).some((value) => !!value && typeof value === 'object'
      && (REFERENCE_KEYS.some((name) => own(value, name)) || (own(value, 'ui') && hasReference(value.params))));
  }

  // A literal element: user, stored, imported or server text, shown as is, without a language claim.
  function element(tag, className, literal) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (literal !== undefined) node.textContent = String(literal ?? '');
    return node;
  }

  // Binds the text of a fresh leaf (no element children) to an authored source.
  function bindLeaf(node, source, params = {}) {
    const R = rules();
    if (R) R.setText(node, source, params);
    else node.textContent = String(source);
    return node;
  }

  function bindAttr(node, attribute, source, params = {}) {
    const R = rules();
    if (R) R.setAttr(node, attribute, source, params);
    else node.setAttribute(attribute, String(source));
    return node;
  }

  // One bound text element. A template that is a single reference, or contains no reference, binds the
  // leaf itself (a lone reference also sets the element's lang). Words mixed with references become a
  // label whose <bdi> parts keep their own language.
  function text(tag, className, source, params = {}) {
    const R = rules();
    let node;
    if (R && hasReference(params) && !SINGLE_PLACEHOLDER.test(source)) node = R.label(source, params, tag);
    else node = bindLeaf(document.createElement(tag), source, params);
    if (className) node.className = className;
    return node;
  }

  // Values joined by ' · ' (literals, {ui}, {de} or canonical references) as one bound element.
  function joined(tag, className, values) {
    const params = {};
    values.forEach((value, index) => { params[`p${index}`] = value; });
    return text(tag, className, values.map((_value, index) => `{p${index}}`).join(' · '), params);
  }

  const kg = (value) => ({ ui: '{weight} kg', params: { weight: { number: Number(value || 0), max: 2 } } });

  // The canonical (non-homebrew) equipment entries of the attached creator data, by id. The same data
  // SrdRulesDisplay is attached with; membership is an identity fact, never a name comparison.
  let indexedData = null;
  let canonicalIndex = new Map();
  function canonicalEntries() {
    const data = typeof srdCreatorData === 'undefined' ? null : srdCreatorData;
    if (data !== indexedData) {
      indexedData = data;
      canonicalIndex = new Map();
      const equipment = data?.equipment || {};
      for (const list of [equipment.armor, equipment.weapons, equipment.items]) {
        for (const entry of Array.isArray(list) ? list : []) {
          if (entry && typeof entry.id === 'string' && entry.id && !entry.homebrew) canonicalIndex.set(entry.id, entry);
        }
      }
    }
    return canonicalIndex;
  }

  // A canonical item name by identity, or the given text literally when the id is not canonical.
  function itemName(itemId, fallback) {
    const name = String(fallback ?? '');
    return typeof itemId === 'string' && canonicalEntries().has(itemId) ? { rule: itemId, fallback: name } : name;
  }

  function displayName(entry) {
    const resolved = window.SrdRulesDisplay?.resolve?.({ rule: entry.id, fallback: entry.name });
    return typeof resolved?.text === 'string' && resolved.text ? resolved.text : String(entry.name ?? '');
  }

  function button(source, className, onClick, params) {
    const node = element('button', className || 'srd-inv-btn');
    node.type = 'button';
    bindLeaf(node, source, params);
    node.addEventListener('click', onClick);
    return node;
  }

  // The <label> wrapper is never bound; its first child span owns the text.
  function labelled(source, control, className, params) {
    const wrap = element('label', className || 'srd-inv-field');
    wrap.append(text('span', 'srd-inv-field-label', source, params), control);
    return wrap;
  }

  function catalogEntries(data) {
    const equipment = data?.equipment || {};
    const out = [];
    (equipment.armor || []).forEach((e) => out.push({ id: e.id, name: e.name, kind: e.category === 'shield' ? 'shield' : 'armor', weightKg: e.weightKg, costCp: e.costCp }));
    (equipment.weapons || []).forEach((e) => out.push({ id: e.id, name: e.name, kind: 'weapon', weightKg: e.weightKg, costCp: e.costCp }));
    (equipment.items || []).forEach((e) => out.push({ id: e.id, name: e.name, kind: e.kind, weightKg: e.weightKg, costCp: e.costCp }));
    // Collation of the rules language at build time; a later switch does not re-sort (nodes keep focus).
    const locale = rulesLocale();
    const named = out.map((entry) => ({ entry, label: displayName(entry) }));
    named.sort((a, b) => a.label.localeCompare(b.label, locale));
    return named.map((row) => row.entry);
  }

  // A failure as a descriptor: a panel or known API code shows its authored text in the rules language.
  // Otherwise the server message stays literal without a language claim: alone in German rules, after the
  // authored generic sentence in English rules; without a message the generic sentence is shown.
  function failure(error) {
    const code = typeof error?.apiError === 'string' ? error.apiError : '';
    if (code && own(ERRORS, code)) return { kind: 'failure', code, source: ERRORS[code] };
    if (code && own(KNOWN_ERRORS, code)) return { kind: 'failure', code, source: KNOWN_ERRORS[code] };
    const message = typeof error?.apiMessage === 'string' ? error.apiMessage.trim() : '';
    return { kind: 'failure', code: code || 'unknown', message };
  }

  function failureNode(content) {
    const box = element('span');
    box.dataset.invError = content.code || 'unknown';
    if (content.source) {
      box.append(text('span', '', content.source));
      return box;
    }
    if (!content.message) {
      box.append(text('span', '', GENERIC_FAILURE));
      return box;
    }
    const lead = element('span');
    lead.dataset.invLocaleOnly = 'en';
    lead.hidden = rulesLocale() !== 'en';
    lead.append(text('span', '', GENERIC_FAILURE), document.createTextNode(' '));
    const server = element('span', '', content.message);
    server.dataset.invServerMessage = '';
    box.append(lead, server);
    return box;
  }

  // Notice: '' | {source, params} (authored) | string (server notes, literal). Error: '' | failure.
  function fillStatus(status) {
    rules()?.clear?.(status);
    status.replaceChildren();
    status.className = `srd-inv-status${current?.error ? ' is-error' : ''}`;
    const content = current?.error || current?.notice;
    if (!content) return;
    if (content.kind === 'failure') status.append(failureNode(content));
    else if (typeof content === 'string') status.append(element('span', '', content));
    else status.append(text('span', '', content.source, content.params || {}));
  }

  function findingNode(finding) {
    const className = `srd-inv-warn${finding?.severity === 'error' ? ' is-error' : ''}`;
    let view = null;
    try { view = window.SrdRulesDisplay?.diagnostic?.(finding) || null; } catch (error) { console.error(error); }
    if (!view?.known) return element('div', className, finding?.message);
    const row = element('div', className);
    row.dataset.diagnosticCode = view.code;
    const lead = element('span');
    lead.dataset.invLocaleOnly = 'en';
    lead.hidden = rulesLocale() !== 'en';
    lead.append(text('span', '', view.lead), document.createTextNode(' '));
    const detail = element('span', '', view.detail);
    detail.dataset.diagnosticDetail = '';
    row.append(lead, detail);
    return row;
  }

  // Locale-dependent structure (generic failure and diagnostic leads) is toggled, never rebuilt.
  function syncLocaleOnly() {
    const root = document.getElementById('srdInventory');
    if (!root) return;
    const english = rulesLocale() === 'en';
    for (const node of root.querySelectorAll('[data-inv-locale-only]')) {
      const hidden = (node.dataset.invLocaleOnly === 'en') !== english;
      if (node.hidden !== hidden) node.hidden = hidden;
    }
  }
  window.addEventListener('vtt:displaychange', () => {
    try { syncLocaleOnly(); } catch (error) { console.error(error); }
  });

  async function request(path, method, body) {
    const base = `/api/srd-creator/characters/${current.character.id}/inventory`;
    return auth.makeAuthRequest(`${base}${path}`, method, body === undefined ? null : body);
  }

  async function change(path, method, body, notice) {
    const status = document.getElementById('srdInvStatus');
    try {
      const payload = await request(path, method, body);
      current.payload = payload;
      current.notice = notice || (payload.notes || []).join(' ') || '';
      current.error = '';
      render();
      current.onChange?.(payload);
    } catch (error) {
      current.error = failure(error);
      if (status) fillStatus(status);
    }
  }

  // Canonical size term by identity; a size the canonical data does not know stays literal.
  const sizeRef = (size) => (typeof size === 'string' && size ? { term: ['sizes', size], fallback: size } : String(size ?? ''));

  function weightBar(weight) {
    const wrap = element('div', 'srd-inv-weight');
    const source = 'Tragelast {carried} von {capacity} ({size}) · Heben/Schieben {lift}';
    const params = () => ({ carried: kg(weight.carriedKg), capacity: kg(weight.capacityKg), size: sizeRef(weight.size), lift: kg(weight.liftKg) });
    wrap.append(text('div', 'srd-inv-weight-text', source, params()));
    const track = element('div', 'srd-inv-weight-track');
    const fill = element('div', `srd-inv-weight-fill${weight.over ? ' is-over' : ''}`);
    fill.style.width = `${Math.min(100, Math.round((weight.carriedKg / Math.max(weight.capacityKg, 1)) * 100))}%`;
    track.append(fill);
    track.setAttribute('role', 'img');
    bindAttr(track, 'aria-label', source, params());
    wrap.append(track);
    if (weight.over) {
      wrap.append(text('div', 'srd-inv-warn', "Über der Tragkraft: Die Bewegungsrate sinkt auf höchstens 1,5 m."));
    }
    wrap.append(text('div', 'srd-inv-weight-detail', "Gegenstände {p0} · Münzen {p1}", { p0: kg(weight.itemsKg), p1: kg(weight.coinsKg) }));
    return wrap;
  }

  // Coin label: canonical abbreviation · canonical coin name by code; payload.coinNames (canonical German)
  // when the attached data does not know the code.
  function coinParams(code, payload) {
    const german = payload.coinNames?.[code];
    if (own(typeof srdCreatorData === 'undefined' ? null : srdCreatorData?.equipment?.coins, code)) {
      return { abbr: { abbr: ['coins', code], fallback: code }, name: { term: ['coins', code], fallback: german || code } };
    }
    return { abbr: code, name: german ? { de: String(german) } : code };
  }

  function coinsBlock(payload) {
    const wrap = element('div', 'srd-inv-coins');
    const inputs = {};
    COIN_ORDER.forEach((code) => {
      const input = element('input', 'srd-inv-coin-input');
      input.type = 'number';
      input.min = '0';
      input.step = '1';
      input.value = String(payload.coins[code] || 0);
      input.disabled = !editable;
      input.id = `srdCoin${code}`;
      inputs[code] = input;
      wrap.append(labelled('{abbr} · {name}', input, 'srd-inv-field srd-inv-coin', coinParams(code, payload)));
    });
    if (editable) {
      wrap.append(button('Münzen speichern', 'srd-inv-btn', () => {
        const coins = {};
        COIN_ORDER.forEach((code) => { coins[code] = Number(inputs[code].value); });
        change('/coins', 'PUT', { coins }, { source: 'Münzen gespeichert.' });
      }));
    }
    return wrap;
  }

  function seedBlock(payload) {
    const wrap = element('div', 'srd-inv-seed');
    wrap.append(text('p', 'srd-sheet-note', "Die Ausgangsausrüstung aus Klasse und Hintergrund ist noch nicht im Inventar. Wähle jeweils das Paket, das du im Ersteller genommen hast. Die Paketangebote hängen von Klasse und Hintergrund ab."));
    if (!editable) return wrap;
    const selects = {};
    [['classPackage', 'Klassenpaket', payload.packages.class], ['backgroundPackage', 'Hintergrundpaket', payload.packages.background]].forEach(([key, source, preset]) => {
      const select = element('select', 'srd-inv-select');
      select.append(bindLeaf(new Option('', ''), 'Bitte wählen'));
      const scope = key === 'classPackage' ? 'class' : 'background';
      // Package labels are server compositions of unproven language: literal.
      for (const option of payload.packageOptions?.[scope] || []) select.append(new Option(option.label, option.id));
      select.value = preset || '';
      selects[key] = select;
      wrap.append(labelled(source, select));
    });
    wrap.append(button('Ausgangsausrüstung übernehmen', 'srd-inv-btn srd-inv-primary', () => {
      const body = {};
      Object.entries(selects).forEach(([key, select]) => { if (select.value) body[key] = select.value; });
      change('/starting-equipment', 'POST', body, { source: 'Ausgangsausrüstung übernommen.' });
    }));
    return wrap;
  }

  function pendingBlock(pending) {
    const wrap = element('div', 'srd-inv-pending');
    pending.forEach((entry) => {
      const row = element('div', 'srd-inv-pending-row');
      const category = own(CHOICE_LABELS, entry.category) ? { ui: CHOICE_LABELS[entry.category] } : String(entry.category ?? '');
      row.append(text('span', 'srd-inv-pending-label', "Noch zu wählen: {p0}{p1}", { p0: category, p1: entry.quantity > 1 ? ` (${entry.quantity}×)` : '' }));
      if (editable) {
        const select = element('select', 'srd-inv-select');
        // Canonical catalog choices: the option value is the identity, the text its canonical name.
        entry.options.forEach((option) => select.append(bindLeaf(new Option('', option.itemId), '{name}', { name: itemName(option.itemId, option.name) })));
        row.append(select);
        row.append(button('Nehmen', 'srd-inv-btn srd-inv-primary', () => change('', 'POST', { itemId: select.value, quantity: entry.quantity || 1, resolve: entry.id }, { source: 'Gegenstand hinzugefügt.' })));
        row.append(button('Verwerfen', 'srd-inv-btn', () => change(`/pending/${encodeURIComponent(entry.id)}`, 'DELETE')));
      }
      wrap.append(row);
    });
    return wrap;
  }

  // Resolve only identity-backed properties. Decorations use structured canonical values, never parsed
  // server/user strings; unknown entries or a mismatched list retain the original German composition.
  function attackProperties(attack, payload) {
    const server = (Array.isArray(attack.properties) ? attack.properties : []).map((value) => String(value ?? ''));
    const item = attack.inventoryId == null ? null : (payload.items || []).find((row) => row.id === attack.inventoryId);
    const weapon = item && item.custom === false ? canonicalEntries().get(item.itemId) : null;
    const canonical = Array.isArray(weapon?.properties) ? weapon.properties : null;
    if (!canonical || canonical.length !== server.length) return server.map((value) => ({ de: value }));
    return canonical.map((property, index) => {
      if (!property || typeof property.name !== 'string' || !property.name) return { de: server[index] };
      const name = { term: ['weaponProperties', property.name], fallback: property.name };
      if (property.range) return { ui: '{name} ({normal}/{long} m)', params: {
        name, normal: { number: property.range.normal, max: 2 }, long: { number: property.range.long, max: 2 },
      } };
      if (property.versatile) return { ui: '{name} ({dice}W{sides})', params: {
        name, dice: property.versatile.dice, sides: property.versatile.sides,
      } };
      return name;
    });
  }

  const damageType = (value) => (GERMAN_DAMAGE_TYPES.has(value) ? { term: ['damageTypes', value], fallback: value } : String(value ?? ''));

  function attacksBlock(payload) {
    const table = element('div', 'srd-inv-attacks');
    payload.attacks.forEach((attack) => {
      const row = element('div', `srd-inv-attack${attack.equipped ? ' is-equipped' : ''}`);
      row.dataset.attackKey = attack.key;
      const head = element('div', 'srd-inv-attack-head');
      head.append(element('strong', '', attack.name));
      if (!attack.proficient) head.append(text('span', 'srd-sheet-tag', "ohne Übung"));
      if (attack.mastery) {
        head.append(text('span', `srd-sheet-tag${attack.masteryActive ? ' is-active' : ''}`, "Meisterschaft {p0}{p1}", {
          p0: { term: ['weaponMasteries', String(attack.mastery)], fallback: String(attack.mastery) },
          p1: attack.masteryActive ? { ui: ' (aktiv)' } : null,
        }));
      }
      row.append(head);
      const rolls = element('div', 'srd-roll-pair');
      rolls.append(srdRollButton({ source: "Angriff {p0}", params: { p0: signed(attack.attackBonus) } }, 'weapon_attack', attack.key, current.character));
      rolls.append(srdRollButton({ source: 'Schaden {damage} {type}', params: { damage: String(attack.damage ?? ''), type: damageType(attack.damageType) } }, 'weapon_damage', attack.key, current.character));
      rolls.append(srdRollButton({ source: "Kritisch" }, 'weapon_damage', attack.key, current.character, 'is-crit-btn', { critical: true }));
      if (attack.versatile) {
        rolls.append(srdRollButton({ source: "Zweihändig {p0}", params: { p0: String(attack.versatile) } }, 'weapon_damage', attack.key, current.character, '', { twoHanded: true }));
      }
      row.append(rolls);
      if(attack.provenance) {
        // Provenance labels and formulas are server text of unproven language: literal.
        const details=element('details','srd-inv-provenance');details.append(text('summary','',"Bonusquellen"));
        for(const value of Object.values(attack.provenance)) {
          details.append(element('strong','',`${value.label}: ${value.total}${value.formula?' · '+value.formula:''}`));
          const list=element('ul','');
          for(const part of value.contributions)list.append(element('li','',`${part.label}: ${part.value>0?'+':''}${part.value}`));
          details.append(list);
        }
        row.append(details);
      }

      const properties = attackProperties(attack, payload);
      if (properties.length) {
        const meta = element('div', 'srd-inv-meta');
        properties.forEach((property, index) => {
          if (index) meta.append(' · ');
          const part = rules()?.label('{property}', { property }) || element('span', '', attack.properties[index]);
          part.className = 'srd-inv-property';
          meta.append(part);
        });
        row.append(meta);
      }
      table.append(row);
    });
    return table;
  }

  // The separate canonical reference of an identity-backed row. Name and price come only from the
  // canonical entry for itemId; the stored row text is never read for it.
  function referenceLine(item) {
    if (item.custom !== false || typeof item.itemId !== 'string' || !item.itemId) return null;
    const entry = canonicalEntries().get(item.itemId);
    if (!entry) return null;
    const cp = Number(entry.costCp);
    const name = { rule: entry.id, fallback: String(entry.name ?? '') };
    const node = Number.isSafeInteger(cp) && cp > 0
      ? text('div', 'srd-inv-meta srd-inv-reference', 'Regelwerk: {name} · {price}', { name, price: { price: cp } })
      : text('div', 'srd-inv-meta srd-inv-reference', 'Regelwerk: {name}', { name });
    node.dataset.referenceId = entry.id;
    return node;
  }

  function itemRow(item) {
    const row = element('li', `srd-inv-item${item.equipped ? ' is-equipped' : ''}`);
    row.dataset.inventoryId = String(item.id);
    const main = element('div', 'srd-inv-item-main');
    const title = element('div', 'srd-inv-item-title');
    title.append(element('strong', '', item.name));
    title.append(own(KIND_LABELS, item.kind) ? text('span', 'srd-sheet-tag', KIND_LABELS[item.kind]) : element('span', 'srd-sheet-tag', item.kind));
    if (item.equipped) title.append(text('span', 'srd-sheet-tag is-active', item.kind === 'weapon' ? "in der Hand" : 'angelegt'));
    if (item.rarity) title.append(element('span', 'srd-sheet-tag', item.rarity));
    if (item.attunement) title.append(text('span', 'srd-sheet-tag', "Einstimmung nötig"));
    if (item.handedOut) title.append(text('span', 'srd-sheet-tag is-active', "von der Spielleitung"));
    main.append(title);
    const reference = referenceLine(item);
    if (reference) main.append(reference);
    // Summary (canonical German), weight and the stored cost, literally.
    const meta = [];
    if (item.summary) meta.push({ de: String(item.summary) });
    meta.push({ ui: '{weight} kg je Stück', params: { weight: { number: Number(item.weightKg || 0), max: 2 } } });
    if (item.cost) meta.push({ ui: 'Wert {cost}', params: { cost: String(item.cost) } });
    main.append(joined('div', 'srd-inv-meta', meta));
    if (item.description && item.kind === 'magic') {
      const details = element('details', 'srd-inv-magic');
      details.append(text('summary', null, "Beschreibung"));
      details.append(element('div', 'srd-inv-meta srd-inv-magic-text', item.description));
      if (item.source) details.append(text('div', 'srd-inv-meta', "Quelle: {p0}", { p0: String(item.source) }));
      main.append(details);
    } else if (item.description) main.append(element('div', 'srd-inv-meta', item.description));
    row.append(main);

    const controls = element('div', 'srd-inv-item-controls');
    const quantity = element('input', 'srd-inv-qty');
    quantity.type = 'number';
    quantity.min = '1';
    quantity.max = '9999';
    quantity.step = '1';
    quantity.value = String(item.quantity);
    quantity.disabled = !editable;
    bindAttr(quantity, 'aria-label', 'Anzahl {name}', { name: String(item.name ?? '') });
    controls.append(quantity);
    controls.append(text('span', 'srd-inv-total', '{weight} kg', { weight: { number: Number(item.totalKg || 0), max: 2 } }));
    if (editable) {
      quantity.addEventListener('change', () => change(`/${item.id}`, 'PATCH', { quantity: Number(quantity.value) }));
      if (['armor', 'shield', 'weapon'].includes(item.kind)) {
        const verb = item.kind === 'weapon' ? ['In die Hand', 'Weglegen'] : ['Anlegen', 'Ablegen'];
        controls.append(button(item.equipped ? verb[1] : verb[0], 'srd-inv-btn', () => change(`/${item.id}`, 'PATCH', { equipped: !item.equipped })));
      }
      controls.append(button('Entfernen', 'srd-inv-btn srd-inv-danger', () => change(`/${item.id}`, 'DELETE', undefined, { source: '{name} entfernt.', params: { name: String(item.name ?? '') } })));
    }
    row.append(controls);
    return row;
  }

  // A catalog search result: the identity is the option value; its text is bound (never rebuilt on a switch).
  function resultOption(entry) {
    const extras = [];
    if (own(KIND_LABELS, entry.kind)) extras.push({ ui: KIND_LABELS[entry.kind] });
    if (entry.costCp) extras.push({ price: Number(entry.costCp) });
    if (entry.weightKg) extras.push(kg(entry.weightKg));
    const params = { name: itemName(entry.id, entry.name) };
    extras.forEach((value, index) => { params[`p${index}`] = value; });
    const template = `{name} (${extras.map((_value, index) => `{p${index}}`).join(', ')})`;
    return bindLeaf(new Option('', entry.id), template, params);
  }

  function addBlock() {
    const wrap = element('div', 'srd-inv-add');
    const search = element('input', 'srd-inv-search');
    search.type = 'search';
    search.id = 'srdInvSearch';
    bindAttr(search, 'placeholder', "Gegenstand suchen (z. B. Seil, Langschwert)");
    const results = element('select', 'srd-inv-select');
    results.id = 'srdInvResults';
    results.size = 1;
    const quantity = element('input', 'srd-inv-qty');
    quantity.type = 'number';
    quantity.min = '1';
    quantity.max = '9999';
    quantity.value = '1';
    quantity.id = 'srdInvAddQty';
    const entries = catalogEntries(srdCreatorData);
    // Matches the canonical German name or the name shown in the current rules language.
    function fill() {
      const locale = rulesLocale();
      const term = search.value.trim().toLocaleLowerCase(locale);
      const matches = entries.filter((entry) => !term || String(entry.name ?? '').toLocaleLowerCase(locale).includes(term)
        || displayName(entry).toLocaleLowerCase(locale).includes(term)).slice(0, 60);
      results.replaceChildren(...matches.map(resultOption));
    }
    search.addEventListener('input', fill);
    fill();
    const row = element('div', 'srd-inv-add-row');
    row.append(labelled('Aus dem Regelwerk', search, 'srd-inv-field srd-inv-grow'), labelled('Treffer', results, 'srd-inv-field srd-inv-grow'), labelled("Anzahl", quantity));
    row.append(button("Hinzufügen", 'srd-inv-btn srd-inv-primary', () => {
      if (!results.value) return;
      change('', 'POST', { itemId: results.value, quantity: Number(quantity.value) }, { source: 'Gegenstand hinzugefügt.' });
    }));
    wrap.append(row);

    const name = element('input', 'srd-inv-search');
    name.id = 'srdInvCustomName';
    name.maxLength = 100;
    const weight = element('input', 'srd-inv-qty');
    weight.type = 'number';
    weight.min = '0';
    weight.step = '0.1';
    weight.value = '0';
    weight.id = 'srdInvCustomWeight';
    const customQty = element('input', 'srd-inv-qty');
    customQty.type = 'number';
    customQty.min = '1';
    customQty.value = '1';
    customQty.id = 'srdInvCustomQty';
    const custom = element('div', 'srd-inv-add-row');
    custom.append(labelled("Eigener Gegenstand", name, 'srd-inv-field srd-inv-grow'), labelled('kg je Stück', weight), labelled("Anzahl", customQty));
    custom.append(button('Eigenen anlegen', 'srd-inv-btn', () => {
      change('', 'POST', { custom: { name: name.value, weightKg: Number(weight.value), quantity: Number(customQty.value) } }, { source: 'Eigener Gegenstand angelegt.' });
    }));
    wrap.append(custom);
    return wrap;
  }

  function render() {
    const root = document.getElementById('srdInventory');
    if (!root || !current) return;
    const payload = current.payload;
    root.replaceChildren();
    root.append(text('div', 'srd-sheet-subtitle', "Inventar und Angriffe"));
    const status = element('div', 'srd-inv-status');
    status.id = 'srdInvStatus';
    status.setAttribute('role', 'status');
    status.setAttribute('aria-live', 'polite');
    fillStatus(status);
    root.append(status);

    if (!payload.seeded) root.append(seedBlock(payload));
    if (payload.pending.length) root.append(pendingBlock(payload.pending));
    root.append(weightBar(payload.weight));
    // Findings are server diagnostics (S5): a known code adds its authored lead in English rules only
    // (toggled by syncLocaleOnly, never rebuilt); the message stays the exact detail. Others stay literal.
    payload.findings.forEach((finding) => root.append(findingNode(finding)));

    root.append(text('div', 'srd-sheet-subtitle', "Angriffe"));
    root.append(attacksBlock(payload));

    root.append(text('div', 'srd-sheet-subtitle', "Münzen"));
    root.append(coinsBlock(payload));

    root.append(text('div', 'srd-sheet-subtitle', "Gegenstände ({p0})", { p0: payload.items.length }));
    if (payload.items.length) {
      const list = element('ul', 'srd-inv-items');
      payload.items.forEach((item) => list.append(itemRow(item)));
      root.append(list);
    } else {
      root.append(text('div', 'sheet-empty', "Noch keine Gegenstände."));
    }
    if (editable) root.append(addBlock());
  }

  /* Loads the inventory into #srdInventory; `onChange(payload)` lets the sheet refresh derived values like the armor class. */
  /* Redraws from the loaded payload after the sheet's `editable` changed (lock); nothing is fetched or saved. */
  window.renderSrdInventory = () => { if (current) render(); };

  window.loadSrdInventory = async function (character, onChange) {
    const root = document.getElementById('srdInventory');
    if (!root) return;
    try {
      const payload = await auth.makeAuthRequest(`/api/srd-creator/characters/${character.id}/inventory`);
      current = { character, payload, onChange, notice: '', error: '' };
      render();
      current.onChange?.(payload);
    } catch (error) {
      root.replaceChildren(text('div', 'sheet-empty', "Das Inventar konnte nicht geladen werden."));
    }
  };
})();
