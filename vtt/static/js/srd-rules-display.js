/* FV01: canonical rule names for module views, pinned to the canonical creator-data hash.
   Independent of creator state (the creator keeps srd-creator-locale.js). Only identities that the
   attached canonical German data proves resolve; a German fallback is marked lang="de" only for
   them. Unknown, user, homebrew and imported values are returned literally without a language. */
(function(){
    'use strict';
    const HASH=/^[a-f0-9]{64}$/;
    const ENDPOINT='/api/srd-creator/creator-display?locale=en&v=';
    const own=(object,key)=>Object.prototype.hasOwnProperty.call(object,key);
    const isRecord=value=>!!value && typeof value==='object' && !Array.isArray(value);
    const list=value=>Array.isArray(value)?value:[];
    const locale=()=>window.VTTI18n?.contentLocale?.()==='en'?'en':'de';
    const cached=new Map(),pending=new Map(); // per canonical hash
    let attachedData=null,attachedSubclasses=null,hash=null;
    let canonical=new Map(),subclasses=new Map(),terms=new Map();
    let display=null,current='canonical',loadSeq=0;

    function addTerm(kind,key,row){
        if(typeof key!=='string' || !key || typeof row.name!=='string' || !row.name)return;
        if(!terms.has(kind))terms.set(kind,new Map());
        if(!terms.get(kind).has(key))terms.get(kind).set(key,row);
    }
    // The same canonical collections as the creator index; term keys are the consumers' identity values.
    function buildIndex(data){
        canonical=new Map();terms=new Map();
        const equipment=isRecord(data.equipment)?data.equipment:{};
        const keep=entry=>isRecord(entry) && typeof entry.id==='string' && entry.id && !entry.homebrew;
        for(const collection of [data.classes,data.species,data.backgrounds,data.feats,data.classOptions,
            equipment.items,equipment.weapons,equipment.armor]){
            for(const entry of list(collection))if(keep(entry))canonical.set(entry.id,entry);
        }
        for(const entry of list(data.classes))for(const row of list(entry?.levels))for(const feature of list(row?.features)){
            if(keep(feature))canonical.set(feature.id,feature);
        }
        if(isRecord(data.spells))for(const [id,entry] of Object.entries(data.spells)){
            if(isRecord(entry) && !entry.homebrew)canonical.set(id,{id,...entry});
        }
        for(const entry of list(data.abilities))if(isRecord(entry))addTerm('abilities',entry.id,{name:entry.name,abbreviation:entry.abbreviation});
        for(const entry of list(data.skills))if(isRecord(entry))addTerm('skills',entry.id,{name:entry.name});
        for(const entry of list(data.alignments))if(isRecord(entry))addTerm('alignments',entry.id,{name:entry.name,abbreviation:entry.abbreviation});
        for(const entry of list(data.languages))if(isRecord(entry))addTerm('languages',entry.id,{name:entry.name});
        if(isRecord(equipment.coins))for(const [code,coin] of Object.entries(equipment.coins)){
            if(isRecord(coin))addTerm('coins',code,{name:coin.name,abbreviation:code});
        }
        for(const weapon of list(equipment.weapons)){
            if(!isRecord(weapon) || weapon.homebrew)continue;
            const damageName={slashing:'Hieb',piercing:'Stich',bludgeoning:'Wucht'}[weapon.damage?.type];
            if(damageName)addTerm('damageTypes',damageName,{name:damageName});
            for(const property of list(weapon.properties))if(isRecord(property))addTerm('weaponProperties',property.name,{name:property.name});
            if(typeof weapon.mastery==='string')addTerm('weaponMasteries',weapon.mastery,{name:weapon.mastery});
        }
        // Species term identities exactly as tools/build_creator_locale.py enumerates them, labelled with
        // the canonical German value. Homebrew species and malformed values contribute nothing.
        const text=value=>typeof value==='string' && value!=='';
        for(const species of list(data.species)){
            if(!keep(species))continue;
            for(const size of list(species.sizes))if(text(size))addTerm('sizes',size,{name:size});
            if(text(species.creatureType))addTerm('creatureTypes',species.creatureType,{name:species.creatureType});
            for(const trait of list(species.traits))if(text(trait))addTerm('speciesTraits',species.id+'/'+trait,{name:trait});
            for(const choice of list(species.choices)){
                if(!isRecord(choice) || choice.kind!=='option' || !text(choice.id))continue;
                for(const option of list(choice.options)){
                    if(!isRecord(option))continue;
                    if(text(option.id))addTerm('speciesOptions',species.id+'/'+choice.id+'/'+option.id,{name:option.name});
                    if(text(option.damageType))addTerm('damageTypes',option.damageType,{name:option.damageType});
                }
            }
        }
    }
    function notify(){
        try{window.VTTI18n?.module?.()?.refresh?.();}catch(error){console.error(error);}
    }
    // Idempotent per hash. A new hash drops the previous overlay and supersedes in-flight loads.
    function attach(options={}){
        const data=isRecord(options.data)?options.data:null;
        const nextHash=typeof options.canonicalHash==='string' && HASH.test(options.canonicalHash)?options.canonicalHash:null;
        const names=isRecord(options.subclassNames)?options.subclassNames:null;
        if(data===attachedData && names===attachedSubclasses && nextHash===hash)return api;
        if(data!==attachedData){buildIndex(data || {});attachedData=data;}
        subclasses=new Map();attachedSubclasses=names;
        for(const [id,value] of Object.entries(names || {})){
            const name=typeof value==='string'?value:isRecord(value) && !value.homebrew && typeof value.name==='string'?value.name:'';
            if(name)subclasses.set(id,name);
        }
        if(nextHash!==hash){hash=nextHash;display=null;current='canonical';loadSeq++;}
        notify();
        return api;
    }
    const overlay=()=>locale()==='en' && current==='ready' && isRecord(display) && display.canonicalHash===hash?display:null;
    const number=value=>new Intl.NumberFormat(locale()==='en'?'en-US':'de-DE',{maximumFractionDigits:2}).format(value);
    function price(value){
        const cp=Number(value);
        if(!Number.isSafeInteger(cp) || cp<=0)return {text:'',lang:null};
        const [code,unit]=cp%100===0?['GM',100]:cp%10===0?['SM',10]:['KM',1];
        const coin=resolve({abbr:['coins',code],fallback:code});
        return {text:number(cp/unit)+' '+coin.text,lang:coin.lang};
    }
    // ref -> {text, lang: 'en'|'de'|null}. English only from the hash-validated overlay for a proven
    // canonical identity; canonical German otherwise (lang only in EN rules); everything else literal.
    function resolve(ref){
        if(!isRecord(ref))return {text:'',lang:null};
        const english=locale()==='en',pinned=overlay();
        const literal={text:ref.fallback===undefined || ref.fallback===null?'':String(ref.fallback),lang:null};
        const german=text=>({text:String(text),lang:english?'de':null});
        if(own(ref,'rule')){
            const id=typeof ref.rule==='string'?ref.rule:'';
            const entry=canonical.get(id),subclass=subclasses.get(id);
            if(!entry && subclass===undefined)return literal;
            const mapped=pinned && isRecord(pinned.names[id])?pinned.names[id].name:null;
            if(typeof mapped==='string' && mapped)return {text:mapped,lang:'en'};
            const name=typeof entry?.name==='string' && entry.name?entry.name:subclass;
            return name?german(name):literal;
        }
        if(own(ref,'term') || own(ref,'abbr')){
            const field=own(ref,'term')?'name':'abbreviation',pair=own(ref,'term')?ref.term:ref.abbr;
            if(!Array.isArray(pair) || pair.length!==2 || typeof pair[0]!=='string' || typeof pair[1]!=='string')return literal;
            const row=terms.get(pair[0])?.get(pair[1]);
            if(!row || typeof row[field]!=='string' || !row[field])return literal;
            const term=pinned && isRecord(pinned.terms[pair[0]+':'+pair[1]])?pinned.terms[pair[0]+':'+pair[1]][field]:null;
            if(typeof term==='string' && term)return {text:term,lang:'en'};
            return german(row[field]);
        }
        if(own(ref,'price'))return price(ref.price);
        return literal;
    }
    async function request(key){
        const response=await fetch(ENDPOINT+encodeURIComponent(key),{credentials:'same-origin',headers:{Accept:'application/json'}});
        if(!response.ok)throw new Error('display unavailable');
        const value=await response.json();
        if(!isRecord(value) || value.schemaVersion!==1 || value.locale!=='en' || value.canonicalHash!==key ||
            !isRecord(value.names) || !isRecord(value.terms))throw new Error('display mismatch');
        cached.set(key,value);
        return value;
    }
    // Follows the current rules locale. Returns false, without touching state, when superseded by a
    // newer load, a locale change or a new hash. No retry, refresh or other request is initiated.
    async function load(){
        const wanted=locale(),seq=++loadSeq,key=hash;
        const stale=()=>seq!==loadSeq || wanted!==locale() || key!==hash;
        if(wanted!=='en'){display=null;current='canonical';notify();return true;}
        if(key && cached.has(key)){display=cached.get(key);current='ready';notify();return true;}
        current='loading';
        try{
            if(!key)throw new Error('missing canonical version');
            if(!pending.has(key))pending.set(key,request(key).finally(()=>pending.delete(key)));
            const value=await pending.get(key);
            if(stale())return false;
            display=value;current='ready';
        }catch(_){
            if(stale())return false;
            display=null;current='fallback';
        }
        notify();
        return true;
    }
    // Source for rule-preview islands; the English entry only for a proven canonical identity.
    function entrySource(id){
        const key=typeof id==='string'?id:'';
        const known=canonical.has(key) || subclasses.has(key);
        const pinned=known?overlay():null;
        const mapped=pinned && isRecord(pinned.names[key])?pinned.names[key]:null;
        if(mapped && typeof mapped.enEntityId==='string' && mapped.enEntityId){
            return {id:mapped.enEntityId,locale:'en',featureIds:mapped.featureIds,differences:mapped.sourceDifferences};
        }
        return {id:key,locale:'de',fallback:known && locale()==='en'};
    }
    /* FV01 S5 diagnostics and provenance labels. Pure: no attach, fetch, state or DOM. Lookup only by the
       server's stable code, provenance key, synthetic source id and structured fields; never by message or
       label text. Leads are generic authored sources (shown by consumers in English rules only); the
       server message stays the exact detail. Codes verified in creator_rules.py (_Findings.add) and
       creator_drafts.py (finalize_blockers); a code missing here falls back to the literal message. */
    const DIAGNOSTICS=Object.freeze({
        'unknown-class':"Eine Klassenangabe ist unbekannt.",
        'no-class':"Es fehlt eine Klasse.",
        'level-cap':"Die Gesamtstufe ist zu hoch.",
        'ability-missing':"Es fehlen Attributswerte.",
        'standard-array':"Die Werte entsprechen nicht dem Standardsatz.",
        'point-buy-range':"Ein Wert liegt außerhalb des Punktekaufs.",
        'point-buy-budget':"Die Punktekosten überschreiten das Budget.",
        'point-buy-unspent':"Es sind noch Punkte übrig.",
        'roll-missing':"Es fehlen Würfelergebnisse.",
        'roll-mismatch':"Die Werte passen nicht zu den Würfelergebnissen.",
        'manual-range':"Ein manueller Attributswert liegt außerhalb des erlaubten Bereichs.",
        'manual-method':"Manuelle Werte folgen keiner Regelmethode.",
        'ability-method':"Es fehlt eine Methode für die Attribute.",
        'background-missing':"Es fehlt ein Hintergrund.",
        'background-bonus':"Der Attributsbonus des Hintergrunds ist nicht korrekt verteilt.",
        'species-missing':"Es fehlt eine Spezies.",
        'species-choice-invalid':"Eine Spezieswahl ist ungültig.",
        'species-choice-missing':"Eine Spezieswahl fehlt.",
        'advancement-slot':"Eine Verbesserung passt zu keiner erreichten Stufe.",
        'advancement-duplicate':"Eine Verbesserung ist doppelt eingetragen.",
        'feat-unknown':"Ein Talent ist unbekannt.",
        'feat-repeat':"Ein Talent wurde mehrfach gewählt.",
        'feat-increase':"Die Attributserhöhung eines Talents fehlt oder ist nicht erlaubt.",
        'asi-pattern':"Die Attributswerterhöhung ist ungültig verteilt.",
        'advancement-kind':"Für eine Verbesserung fehlt die Art.",
        'ability-cap':"Ein Attribut überschreitet sein Maximum.",
        'advancement-missing':"Eine Verbesserung fehlt.",
        'multiclass-prerequisite':"Mehrklassigkeit verlangt Mindestwerte in den Hauptattributen.",
        'subclass-missing':"Es fehlt eine Unterklasse.",
        'subclass-invalid':"Eine Unterklasse ist ungültig.",
        'subclass-early':"Eine Unterklasse ist auf dieser Stufe noch nicht verfügbar.",
        'class-skills':"Die Klassenfertigkeiten sind unvollständig oder ungültig.",
        'skill-duplicate':"Eine Fertigkeitsübung ist doppelt.",
        'multiclass-skills':"Die Fertigkeiten aus Mehrklassigkeit sind unvollständig oder ungültig.",
        'homebrew-category':"Für eine Verbesserung ist ein allgemeines Talent nötig.",
        'homebrew-prerequisite':"Eine Talentvoraussetzung ist nicht erfüllt.",
        'expertise-without-proficiency':"Expertise setzt Übung voraus.",
        'expertise-missing':"Es fehlen Expertise-Fertigkeiten.",
        'expertise-extra':"Es sind zu viele Expertise-Fertigkeiten gewählt.",
        'choice-missing':"Eine Klassenwahl fehlt.",
        'choice-invalid':"Eine Klassenwahl ist ungültig.",
        'mastery-proficiency':"Waffenbeherrschung setzt Waffenübung voraus.",
        'class-option-prerequisite':"Eine Voraussetzung der Klassenoption ist nicht erfüllt.",
        'choice-duplicate':"Eine Option wurde mehrfach gewählt.",
        'hp-roll':"Ein gewürfelter Trefferpunktwert liegt außerhalb des Würfels.",
        'armor-unknown':"Die Rüstung ist unbekannt.",
        'shield-untrained':"Für Schilde fehlt die Übung.",
        'armor-is-shield':"Ein Schild gehört in das Schild-Feld.",
        'armor-strength':"Die Rüstung verlangt mehr Stärke.",
        'armor-stealth':"Die Rüstung behindert Heimlichkeit.",
        'armor-untrained':"Für diese Rüstung fehlt die Übung.",
        'cantrips-missing':"Es fehlen Zaubertricks.",
        'cantrips-extra':"Es sind zu viele Zaubertricks gewählt.",
        'cantrip-invalid':"Ein Zaubertrick ist ungültig.",
        'spellbook-missing':"Das Zauberbuch ist unvollständig.",
        'spell-invalid':"Ein Zauber ist ungültig.",
        'prepared-not-in-book':"Ein vorbereiteter Zauber fehlt im Zauberbuch.",
        'prepared-missing':"Es fehlen vorbereitete Zauber.",
        'prepared-extra':"Es sind zu viele Zauber vorbereitet.",
        'spell-grade':"Ein Zauber übersteigt deine Zauberplätze.",
        'override-unknown':"Eine manuelle Änderung ist unbekannt.",
        'override-invalid':"Eine manuelle Änderung ist ungültig.",
        'override-active':"Ein Wert ist manuell geändert.",
        'name-missing':"Es fehlt ein Name.",
        'armor-not-in-package':"Die Rüstung ist nicht in den Startpaketen enthalten.",
        'shield-not-in-package':"Die Startpakete enthalten keinen Schild.",
    });
    const MULTICLASS_LEAD="Mehrklassigkeit verlangt Mindestwerte in den Hauptattributen.";
    const RULE_PREFIX="Regel:";
    // {known, code, severity, lead, detail}: lead is an authored source or null; detail the exact message.
    function diagnostic(item){
        const record=isRecord(item)?item:{};
        const code=typeof record.code==='string'?record.code:'';
        const known=!!code && own(DIAGNOSTICS,code);
        return {known,code:known?code:null,severity:typeof record.severity==='string'?record.severity:'',
            lead:known?DIAGNOSTICS[code]:null,detail:record.message===undefined || record.message===null?'':String(record.message)};
    }
    // Ineligible, not owned multiclass option: generic lead plus the exact server reason.
    function multiclassReason(option){
        const record=isRecord(option)?option:{};
        const detail=typeof record.reason==='string'?record.reason:'';
        return {known:!!detail && record.owned!==true && record.eligible===false,lead:MULTICLASS_LEAD,detail};
    }
    const ABILITY_KEYS=new Set(['str','dex','con','int','wis','cha']);
    const SIMPLE_KEYS=Object.freeze({'hp.max':"Trefferpunkte",armorClass:"Rüstungsklasse",speed:"Bewegungsrate (m)",
        initiative:"Initiative",proficiencyBonus:"Übungsbonus",passivePerception:"Passive Wahrnehmung"});
    const SKILL_ID=/^[a-z][a-z0-9-]*$/;
    const split=value=>{const at=value.indexOf('.');return at<0?[value,'']:[value.slice(0,at),value.slice(at+1)];};
    const ability=(a,fallback)=>({term:['abilities',a],fallback:String(fallback ?? '')});
    const abbr=(a,fallback)=>({abbr:['abilities',a],fallback:String(fallback ?? '')});
    // A canonical class reference from the consumer's resolver; anything else (homebrew, unknown) is null.
    function classReference(ctx,classKey){
        if(typeof classKey!=='string' || !classKey || typeof ctx?.classRef!=='function')return null;
        let value=null;
        try{value=ctx.classRef(classKey);}catch(_){return null;}
        return isRecord(value) && typeof value.rule==='string' && value.rule?value:null;
    }
    // Summary label of one provenance row: {source, params} or null (keep the server label literally).
    function provenanceLabel(key,value,ctx){
        if(typeof key!=='string')return null;
        const fallback=isRecord(value) && typeof value.label==='string'?value.label:'';
        if(own(SIMPLE_KEYS,key))return {source:SIMPLE_KEYS[key],params:{}};
        const [head,rest]=split(key);
        if(head==='ability' && ABILITY_KEYS.has(rest))return {source:'{name}',params:{name:ability(rest,fallback)}};
        // Composite labels need the attached ability term; without it the server label stays literal.
        const known=ABILITY_KEYS.has(rest) && !!terms.get('abilities')?.has(rest);
        if(head==='modifier' && known)return {source:"{ability}-Modifikator",params:{ability:ability(rest,fallback)}};
        if(head==='save' && known)return {source:"{ability}-Rettungswurf",params:{ability:ability(rest,fallback)}};
        if(head==='skill' && SKILL_ID.test(rest) && terms.get('skills')?.has(rest))return {source:'{name}',params:{name:{term:['skills',rest],fallback}}};
        if(head==='spellAttack' || head==='spellSaveDc'){
            const reference=classReference(ctx,rest);
            if(!reference)return null;
            return {source:head==='spellAttack'?"Zauberangriff ({name})":"Zauber-SG ({name})",params:{name:reference}};
        }
        return null;
    }
    // One contribution: label {source, params} | null (literal) and internal (a recognised synthetic id
    // whose raw value must not be printed as a source).
    function partLabel(part,key,ctx){
        const none={label:null,internal:false};
        const source=isRecord(part) && isRecord(part.source)?part.source:null;
        const id=typeof source?.id==='string'?source.id:'';
        if(!id)return none;
        const fallback=typeof part.label==='string'?part.label:'';
        const [head,rest]=split(id);
        const fixed=label=>({label:{source:label,params:{}},internal:true});
        if(id==='ability-cap')return fixed("Attributsmaximum");
        if(id==='armor.unarmored')return fixed("Ungerüstete Basis");
        if(id==='equipment.shield')return fixed("Schild");
        if(id==='proficiencyBonus')return fixed("Übungsbonus");
        if(head==='abilityBase' && ABILITY_KEYS.has(rest))return fixed("Grundwert");
        if(head==='ability' && ABILITY_KEYS.has(rest))return fixed("Abrunden((Attribut − 10) / 2)");
        if(head==='modifier' && ABILITY_KEYS.has(rest)){
            const keyText=typeof key==='string'?key:'';
            if(keyText.startsWith('save.') || keyText.startsWith('skill.'))return {label:{source:'{name}',params:{name:ability(rest,fallback)}},internal:true};
            if(keyText==='armorClass'){
                const first=Array.isArray(ctx?.contributions)?ctx.contributions[0]:null;
                const firstId=typeof first?.source?.id==='string'?first.source.id:'';
                if(firstId && ctx?.armorIds instanceof Set && ctx.armorIds.has(firstId)){
                    // Needs the attached abbreviation; otherwise the server label stays literal.
                    if(!terms.get('abilities')?.has(rest))return none;
                    return {label:{source:"{abbr} (nach Rüstungslimit)",params:{abbr:abbr(rest,rest)}},internal:true};
                }
            }
            return {label:{source:'{abbr}',params:{abbr:abbr(rest,fallback)}},internal:true};
        }
        if(id==='levels.proficiencyBonus'){
            const level=Number(ctx?.level);
            return Number.isSafeInteger(level) && level>0?{label:{source:"Gesamtstufe {level}",params:{level}},internal:true}:none;
        }
        if(head==='levels' && /^[1-9][0-9]?$/.test(rest)){
            const reference=classReference(ctx,source.classKey);
            if(!reference)return none;
            return {label:{source:"{method} · Stufe {level} · {class}",params:{method:fallback,level:Number(rest),class:reference}},internal:true};
        }
        if(head==='proficiency' && SKILL_ID.test(rest))
            return fixed(source.expertiseSelection==='skills.expertise'?"Expertise":"Fertigkeitsübung");
        if(head==='class' && classReference(ctx,rest))return fixed("Rettungswurf-Übung");
        if(id==='skill.wahrnehmung' && terms.get('skills')?.has('wahrnehmung'))
            return {label:{source:'{name}',params:{name:{term:['skills','wahrnehmung'],fallback}}},internal:true};
        if(head==='advancements' && /^[0-9]+$/.test(rest))return fixed("Attributswerterhöhung");
        if(head==='overrides' && rest){
            const match=(Array.isArray(ctx?.overrides)?ctx.overrides:[]).find(entry=>isRecord(entry) && entry.key===rest);
            if(!match || typeof match.reason!=='string')return none;
            return {label:{source:"Manuell: {reason}",params:{reason:match.reason}},internal:true};
        }
        return none;
    }
    const api=Object.freeze({attach,load,state:()=>current,resolve,entrySource,
        diagnostic,multiclassReason,provenanceLabel,partLabel,diagnosticCodes:()=>Object.keys(DIAGNOSTICS),rulePrefix:RULE_PREFIX});
    window.SrdRulesDisplay=api;
})();
