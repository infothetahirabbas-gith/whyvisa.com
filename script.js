// WhyVisa.com: navigation, search, filters
function wvEsc(t){return String(t).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];});}
function wvSearch(index,q,limit){
  var toks=q.toLowerCase().split(/\s+/).filter(Boolean);
  if(!toks.length)return [];
  var scored=[];
  index.forEach(function(it){
    var title=it.title.toLowerCase(),hay=(it.title+' '+it.type+' '+(it.keywords||'')).toLowerCase(),score=0;
    var syn={uk:['uk','united kingdom'],usa:['usa','united states'],uae:['uae','united arab emirates'],
      america:['america','united states'],britain:['britain','united kingdom']};
    for(var i=0;i<toks.length;i++){
      var alts=syn[toks[i]]||[toks[i]],hit=-1;
      for(var j=0;j<alts.length;j++){if(hay.indexOf(alts[j])>-1){hit=j;break;}}
      if(hit===-1){score-=100;continue;}
      score+=title.indexOf(alts[hit])===0?5:(title.indexOf(alts[hit])>-1?3:1);
    }
    if(title.indexOf(q.toLowerCase())>-1)score+=4;
    if(/^(Country|Country visa|Visa category|Explore category)$/.test(it.type))score+=2;
    scored.push({it:it,score:score});
  });
  var full=scored.filter(function(x){return x.score>0;});
  var pool=full.length?full:scored.filter(function(x){return x.score>-100;});
  pool.sort(function(a,b){return b.score-a.score;});
  return pool.slice(0,limit||120).map(function(x){return x.it;});
}
(function(){
  var y=document.getElementById('year'); if(y) y.textContent=new Date().getFullYear();

  // Dropdowns: click toggles (hover handled in CSS), Esc / outside click closes
  var drops=document.querySelectorAll('.has-drop');
  drops.forEach(function(d){
    var btn=d.querySelector('.nav-link');
    if(!btn) return;
    btn.addEventListener('click',function(e){
      var was=d.classList.contains('open');
      drops.forEach(function(x){x.classList.remove('open');var b=x.querySelector('.nav-link');if(b)b.setAttribute('aria-expanded','false');});
      if(!was){d.classList.add('open');btn.setAttribute('aria-expanded','true');}
      e.stopPropagation();
    });
  });
  document.addEventListener('click',function(e){
    if(!e.target.closest('.has-drop')) drops.forEach(function(x){x.classList.remove('open');});
  });
  document.addEventListener('keydown',function(e){
    if(e.key==='Escape'){drops.forEach(function(x){x.classList.remove('open');});closeDrawer();}
  });

  // Header search toggle
  var sBtn=document.getElementById('searchToggle'),sBar=document.getElementById('headerSearch');
  if(sBtn&&sBar) sBtn.addEventListener('click',function(){
    sBar.classList.toggle('open');
    var i=sBar.querySelector('input'); if(i&&sBar.classList.contains('open')) i.focus();
  });

  // Mobile drawer
  var burger=document.getElementById('burger'),drawer=document.getElementById('drawer'),scrim=document.getElementById('scrim');
  function closeDrawer(){if(drawer)drawer.classList.remove('open');if(scrim)scrim.classList.remove('open');if(burger)burger.setAttribute('aria-expanded','false');}
  if(burger) burger.addEventListener('click',function(){drawer.classList.add('open');scrim.classList.add('open');burger.setAttribute('aria-expanded','true');});
  if(scrim) scrim.addEventListener('click',closeDrawer);
  var dClose=document.getElementById('drawerClose'); if(dClose) dClose.addEventListener('click',closeDrawer);
  // Hero visa search -> canonical combo or country purpose section.
  // Nationality is carried through and explained on the destination page,
  // because requirements differ by passport.
  var hero=document.getElementById('heroSearch');
  if(hero) hero.addEventListener('submit',function(e){
    e.preventDefault();
    var dest=document.getElementById('destCountry').value;
    var purpose=document.getElementById('purpose').value;
    var nat=document.getElementById('nationality').value;
    if(!dest){window.location.href='/countries/';return;}
    var q=nat&&nat!=='other'?'?nationality='+encodeURIComponent(nat):'';
    var combos=(hero.getAttribute('data-combos')||'').split(',');
    if(purpose&&combos.indexOf(dest+':'+purpose)>-1){
      window.location.href='/countries/'+dest+'/visas/'+purpose+'/'+q;return;}
    window.location.href='/countries/'+dest+'/'+q+(purpose?'#visas-by-purpose':'');
  });

  // Destination pages: explain the nationality carried from hero search.
  (function(){
    var nat=new URLSearchParams(window.location.search).get('nationality');
    if(!nat||!/^\/countries\//.test(window.location.pathname))return;
    var main=document.querySelector('main'); if(!main)return;
    var note=document.createElement('div');
    note.className='note';note.setAttribute('role','status');
    note.innerHTML='<p><strong>Your nationality selection matters.</strong> '+
      'Visa requirements, documents and fees differ by passport and residence status. '+
      'Use this page to identify the route, then confirm the exact criteria for your '+
      'nationality on the official immigration authority before applying or paying anyone.</p>';
    var wrap=main.querySelector('.wrap')||main;
    wrap.insertBefore(note,wrap.firstChild);
  })();

  // Region filter (country directory)
  var filterBtns=document.querySelectorAll('[data-filter]');
  if(filterBtns.length){
    filterBtns.forEach(function(b){
      b.addEventListener('click',function(){
        filterBtns.forEach(function(x){x.classList.remove('active');});
        b.classList.add('active');
        var f=b.getAttribute('data-filter');
        document.querySelectorAll('[data-region]').forEach(function(card){
          card.style.display=(f==='All'||card.getAttribute('data-region')===f)?'':'none';
        });
      });
    });
  }

  // Back to top
  var toTop=document.getElementById('toTop');
  if(toTop){
    window.addEventListener('scroll',function(){toTop.classList.toggle('show',window.scrollY>600);});
    toTop.addEventListener('click',function(){window.scrollTo({top:0,behavior:'smooth'});});
  }

  // Search page (client-side index)
  var results=document.getElementById('searchResults');
  if(results){
    var params=new URLSearchParams(window.location.search);
    var q=(params.get('q')||'').trim().toLowerCase();
    var input=document.getElementById('searchInput'); if(input) input.value=params.get('q')||'';
    fetch('/search-index.json').then(function(r){return r.json();}).then(function(index){
      var hits=q?wvSearch(index,q,1000):[];
      if(!q){results.innerHTML='<p class="lead">Type a country, visa type or guide topic above to search the catalogue.</p>';return;}
      if(!hits.length){results.innerHTML='<p class="lead">No matches for “'+wvEsc(q)+'”. Try a country name (e.g. Canada) or a purpose (e.g. student, work, tourist).</p>';return;}
      results.innerHTML='<p><strong>'+hits.length+' result'+(hits.length>1?'s':'')+'</strong> for “'+wvEsc(q)+'”'+
        (hits.length>120?' (showing first 120, add more words to narrow)':'')+'</p>'+
        '<div class="link-grid">'+hits.slice(0,120).map(function(it){
          return '<a href="'+wvEsc(it.url)+'">'+wvEsc(it.title)+'<br><small>'+wvEsc(it.type)+'</small></a>';
        }).join('')+'</div>';
    }).catch(function(){results.innerHTML='<p>Search index could not be loaded. Browse <a href="/countries/">countries</a> or <a href="/visas/">visa types</a>.</p>';});
  }
})();

// Animations: scroll reveal (staggered) and animated stat counters.
// Respects prefers-reduced-motion; content stays visible without JS.
(function(){
  var reduced=window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  document.documentElement.classList.add('js');
  var items=document.querySelectorAll('.card,.step,.link-grid a,.section-media,.note,.cta-band,.stat-card,.split-media,.detail-card,.prose-card');
  if(reduced||!('IntersectionObserver' in window)){
    items.forEach(function(el){el.classList.add('reveal','in');});
  }else{
    var io=new IntersectionObserver(function(entries){
      entries.forEach(function(en){
        if(en.isIntersecting){en.target.classList.add('in');io.unobserve(en.target);}
      });
    },{threshold:0.12,rootMargin:'0px 0px -40px 0px'});
    items.forEach(function(el,i){
      el.classList.add('reveal');
      el.style.transitionDelay=((i%6)*60)+'ms';
      io.observe(el);
    });
  }
  var counters=document.querySelectorAll('[data-count]');
  function runCounter(el){
    var target=parseInt(el.getAttribute('data-count'),10)||0;
    if(reduced){el.textContent=target;return;}
    var start=null,dur=1400;
    function tick(ts){
      if(!start)start=ts;
      var p=Math.min((ts-start)/dur,1);
      el.textContent=Math.round(target*(1-Math.pow(1-p,3)));
      if(p<1)requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);
  }
  if('IntersectionObserver' in window){
    var cio=new IntersectionObserver(function(entries){
      entries.forEach(function(en){
        if(en.isIntersecting){runCounter(en.target);cio.unobserve(en.target);}
      });
    },{threshold:0.4});
    counters.forEach(function(el){cio.observe(el);});
  }else{
    counters.forEach(runCounter);
  }
})();

// FAQ accordion: plus icon rotates to a cross, one open at a time.
(function(){
  var items=document.querySelectorAll('.faq-item');
  items.forEach(function(item){
    var btn=item.querySelector('.faq-q');
    if(!btn)return;
    btn.addEventListener('click',function(){
      var was=item.classList.contains('open');
      items.forEach(function(x){
        x.classList.remove('open');
        var b=x.querySelector('.faq-q'); if(b)b.setAttribute('aria-expanded','false');
      });
      if(!was){item.classList.add('open');btn.setAttribute('aria-expanded','true');}
    });
  });
})();

// Contact form: validates, generates an enquiry reference and prepares a
// ready-to-copy enquiry. Nothing is sent by the website itself, and no
// direct email address is published or embedded.
(function(){
  var form=document.getElementById('contactForm');
  if(!form)return;
  var prepared='';
  form.addEventListener('submit',function(e){
    e.preventDefault();
    var name=document.getElementById('cfName').value.trim();
    var email=document.getElementById('cfEmail').value.trim();
    var subject=document.getElementById('cfSubject').value.trim();
    var message=document.getElementById('cfMessage').value.trim();
    var err=document.getElementById('cfError');
    var success=document.getElementById('cfSuccess');
    function fail(msg){err.textContent=msg;err.hidden=false;if(success)success.hidden=true;}
    err.hidden=true;
    if(!name)return fail('Please enter your name.');
    if(!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email))return fail('Please enter a valid email address.');
    if(!subject)return fail('Please enter a subject or topic.');
    if(message.length<10)return fail('Please write a message of at least 10 characters.');
    var now=new Date();
    var stamp=now.getFullYear()+String(now.getMonth()+1).padStart(2,'0')+String(now.getDate()).padStart(2,'0');
    var ref='WV-'+stamp+'-'+Math.random().toString(36).slice(2,6).toUpperCase();
    prepared='['+ref+'] '+subject+'\n\nEnquiry reference: '+ref+'\nName: '+name+
      '\nEmail: '+email+'\nSubject: '+subject+'\n\n'+message+
      '\n\nPrepared on the WhyVisa.com contact form.';
    document.getElementById('cfRef').textContent=ref;
    document.getElementById('cfCopyNote').textContent='';
    success.hidden=false;
    success.scrollIntoView({behavior:'smooth',block:'nearest'});
  });
  var copyBtn=document.getElementById('cfCopy');
  if(copyBtn)copyBtn.addEventListener('click',function(){
    var note=document.getElementById('cfCopyNote');
    function done(){note.textContent='Enquiry copied. Paste it into your preferred channel to reach us.';}
    function fallback(){
      var ta=document.createElement('textarea');
      ta.value=prepared;ta.setAttribute('readonly','');
      ta.style.position='absolute';ta.style.left='-9999px';
      document.body.appendChild(ta);ta.select();
      try{document.execCommand('copy');done();}
      catch(err){note.textContent='Copy did not work in this browser. Please select and copy your enquiry manually.';}
      document.body.removeChild(ta);
    }
    if(!prepared)return;
    if(navigator.clipboard&&navigator.clipboard.writeText){
      navigator.clipboard.writeText(prepared).then(done,fallback);
    }else{fallback();}
  });
})();

// Resources hub filter: live text filter over resource cards with count.
(function(){
  var input=document.getElementById('resFilter');
  if(!input)return;
  var cards=document.querySelectorAll('[data-res-card]');
  var count=document.getElementById('resCount');
  input.addEventListener('input',function(){
    var q=input.value.trim().toLowerCase(),shown=0;
    cards.forEach(function(card){
      var hit=!q||card.textContent.toLowerCase().indexOf(q)>-1;
      card.style.display=hit?'':'none';
      if(hit)shown++;
    });
    if(count)count.textContent='Showing '+shown+' of '+cards.length+' resources.';
  });
})();

// Interactive document checklist: tick items, progress count updates.
(function(){
  var boxes=document.querySelectorAll('[data-check]');
  if(!boxes.length)return;
  var progress=document.getElementById('checkProgress');
  function update(){
    var done=0;
    boxes.forEach(function(b){
      b.closest('.check-item').classList.toggle('done',b.checked);
      if(b.checked)done++;
    });
    if(progress)progress.textContent=done+' of '+boxes.length+' prepared.';
  }
  boxes.forEach(function(b){b.addEventListener('change',update);});
  update();
})();

// Article archive: search + country/category/topic filters, date/title sort,
// load-more pagination (8 at a time). Works on /articles/ and filtered archives.
(function(){
  var grid=document.getElementById('articleGrid');
  if(!grid)return;
  var cards=Array.prototype.slice.call(grid.querySelectorAll('.article-card'));
  var search=document.getElementById('artSearch'),country=document.getElementById('artCountry'),
      category=document.getElementById('artCategory'),topic=document.getElementById('artTopic'),
      sort=document.getElementById('artSort'),more=document.getElementById('artMore'),
      count=document.getElementById('artCount');
  var shown=8;
  function apply(reset){
    if(reset)shown=8;
    var q=(search.value||'').trim().toLowerCase();
    var hits=cards.filter(function(card){
      if(q&&card.textContent.toLowerCase().indexOf(q)===-1)return false;
      if(country.value&&card.getAttribute('data-country')!==country.value)return false;
      if(category.value&&card.getAttribute('data-category')!==category.value&&
         card.getAttribute('data-visa')!==category.value)return false;
      if(topic.value&&card.getAttribute('data-topic')!==topic.value)return false;
      return true;
    });
    hits.sort(function(a,b){
      if(sort.value==='old')return a.getAttribute('data-date')<b.getAttribute('data-date')?-1:1;
      if(sort.value==='title')return a.getAttribute('data-title')<b.getAttribute('data-title')?-1:1;
      return a.getAttribute('data-date')>b.getAttribute('data-date')?-1:1;
    });
    cards.forEach(function(c){c.style.display='none';});
    hits.slice(0,shown).forEach(function(c){c.style.display='';grid.appendChild(c);});
    if(count)count.textContent='Showing '+Math.min(shown,hits.length)+' of '+hits.length+' articles.';
    if(more)more.style.display=hits.length>shown?'':'none';
  }
  [search,country,category,topic,sort].forEach(function(el){
    if(el)el.addEventListener('input',function(){apply(true);});
    if(el)el.addEventListener('change',function(){apply(true);});
  });
  if(more)more.addEventListener('click',function(){shown+=8;apply(false);});
  apply(true);
})();

// Listing search on category/guide archive heroes: filters article cards on page.
(function(){
  var inputs=document.querySelectorAll('.listing-search');
  inputs.forEach(function(input){
    input.addEventListener('input',function(){
      var q=input.value.trim().toLowerCase();
      document.querySelectorAll('.article-card').forEach(function(card){
        card.style.display=(!q||card.textContent.toLowerCase().indexOf(q)>-1)?'':'none';
      });
    });
  });
})();

// Header search autocomplete: grouped real index suggestions, keyboard nav, clear.
(function(){
  var input=document.getElementById('headerSearchInput'),box=document.getElementById('searchSuggest'),
      clear=document.getElementById('searchClear');
  if(!input||!box)return;
  var index=null,active=-1;
  function load(){if(index)return Promise.resolve(index);
    return fetch('/search-index.json').then(function(r){return r.json();}).then(function(d){index=d;return d;});}
  function render(q){
    if(!q){box.hidden=true;input.setAttribute('aria-expanded','false');return;}
    load().then(function(d){
      var hits=wvSearch(d,q,12);
      if(!hits.length){box.innerHTML='<p>No results for this search. Try a country, visa type or guide.</p>';}
      else{
        var groups={};hits.forEach(function(h){(groups[h.type]=groups[h.type]||[]).push(h);});
        box.innerHTML=Object.keys(groups).map(function(g){
          return '<p class="nav-head">'+wvEsc(g)+'</p>'+groups[g].map(function(h){
            return '<a role="option" href="'+wvEsc(h.url)+'">'+wvEsc(h.title)+'</a>';}).join('');
        }).join('');
      }
      box.hidden=false;input.setAttribute('aria-expanded','true');active=-1;
    });
  }
  input.addEventListener('input',function(){render(input.value.trim().toLowerCase());});
  input.addEventListener('keydown',function(e){
    var links=box.querySelectorAll('a');
    if(e.key==='ArrowDown'||e.key==='ArrowUp'){
      e.preventDefault();if(!links.length)return;
      active=e.key==='ArrowDown'?Math.min(active+1,links.length-1):Math.max(active-1,0);
      links.forEach(function(a,i){a.classList.toggle('active',i===active);});
    }else if(e.key==='Enter'&&active>-1&&links[active]){e.preventDefault();window.location.href=links[active].href;}
    else if(e.key==='Escape'){box.hidden=true;}
  });
  if(clear)clear.addEventListener('click',function(){input.value='';box.hidden=true;input.focus();});
  document.addEventListener('click',function(e){if(!e.target.closest('.header-search'))box.hidden=true;});
})();

// Perfection overhaul: header shrink, scroll progress, card tilt, hero parallax, reveal stagger
(function(){
  var header=document.getElementById('siteHeader'),prog=document.getElementById('scrollProgress');
  var heroBg=document.querySelector('.hero-bg');
  var reduced=window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  function onScroll(){
    var y=window.scrollY||0;
    if(header)header.classList.toggle('scrolled',y>40);
    if(prog){var h=document.documentElement.scrollHeight-window.innerHeight;
      prog.style.width=(h>0?Math.min(100,y/h*100):0)+'%';}
    if(heroBg&&!reduced&&y<900)heroBg.style.translate='0 '+(y*0.16)+'px';
  }
  window.addEventListener('scroll',onScroll,{passive:true});onScroll();
  // 3D tilt on cards, pointer-fine devices only
  if(!reduced&&window.matchMedia('(pointer: fine)').matches){
    document.querySelectorAll('.card').forEach(function(card){
      card.addEventListener('pointermove',function(e){
        var r=card.getBoundingClientRect();
        var x=(e.clientX-r.left)/r.width-0.5,y=(e.clientY-r.top)/r.height-0.5;
        card.style.transform='translateY(-7px) scale(1.018) perspective(800px) rotateX('+(-y*5)+'deg) rotateY('+(x*6)+'deg)';
      });
      card.addEventListener('pointerleave',function(){card.style.transform='';});
    });
  }
})();
(function(){var t=document.getElementById('marqueeTrack');
 if(t)t.innerHTML+=t.innerHTML;})();
