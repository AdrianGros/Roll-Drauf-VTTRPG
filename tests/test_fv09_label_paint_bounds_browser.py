"""An unchanged tall legacy glyph must survive a nearby partial map redraw."""
from tests import test_fv05_tile_transform_browser as tile_browser
from tests import test_mapmaker_browser as map_browser

engine=tile_browser.engine
preview_origin=map_browser.preview_origin


def test_legacy_glyph_overhang_survives_partial_redraw(engine,preview_origin):
    page=engine[1].new_page();page.goto(preview_origin+'/mapmaker/credits.html')
    data=page.evaluate('''async()=>{
      const s=await import('./js/snapshot.js'),m=await import('./js/document.js'),r=await import('./js/render.js');await s.loadSnapshotFonts();
      const raw={format:'rd-mapmaker',version:1,meta:{title:'Legacy paint bounds'},size:{w:512,h:512},layers:[{id:'labels',kind:'labels',name:'Places',items:[
        {id:'wald',x:368,y:320,text:'Wald',style:'town',size:30,rot:0,color:'#3b2a1a',pin:true,place:{kind:'landmark',lore:''}}
      ]}]};
      const palette={stamps:new Map(),packs:[],ensureDocumentImages:async()=>{}},doc=await m.materialize(m.validateDocument(raw,{knownAssets:palette.stamps})),renderer=new r.Renderer(palette);renderer.setDocument(doc);
      const label=doc.layers[0].items[0],geometry=r.labelBounds(label),before=renderer.composite.getContext('2d').getImageData(0,0,512,512).data;
      renderer.renderRegion({x:46,y:206,w:420,h:60});
      const after=renderer.composite.getContext('2d').getImageData(0,0,512,512).data,full=renderer.renderExport(1).getContext('2d').getImageData(0,0,512,512).data;
      return {legacyGeometryTop:geometry.y,unchanged:after.every((v,i)=>v===before[i]),exportMatch:after.every((v,i)=>v===full[i]),changedChannels:after.reduce((n,v,i)=>n+(v!==before[i]),0)};
    }''');page.close()
    assert data['legacyGeometryTop']==267.5
    assert data['unchanged'] and data['exportMatch'],data
