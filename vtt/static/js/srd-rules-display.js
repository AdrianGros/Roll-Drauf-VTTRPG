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
    const api=Object.freeze({attach,load,state:()=>current,resolve,entrySource});
    window.SrdRulesDisplay=api;
})();
