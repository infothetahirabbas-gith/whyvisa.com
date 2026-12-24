// WhyVisa.com: navigation, search, filters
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
  // Drawer submenus: keep aria-expanded in sync (arrow rotates via CSS)
  if(drawer) drawer.querySelectorAll('details').forEach(function(d){
    var sum=d.querySelector('summary');
    if(!sum)return;
    sum.setAttribute('aria-expanded',d.open?'true':'false');
    d.addEventListener('toggle',function(){
      sum.setAttribute('aria-expanded',d.open?'true':'false');
    });
  });

  // Hero visa search -> destination country page
  var hero=document.getElementById('heroSearch');
  if(hero) hero.addEventListener('submit',function(e){
    e.preventDefault();
    var dest=document.getElementById('destCountry').value;
    var purpose=document.getElementById('purpose').value;
    var nat=document.getElementById('nationality').value;
    if(!dest){window.location.href='/countries/';return;}
    var q=[]; if(purpose)q.push('purpose='+encodeURIComponent(purpose));
    if(nat)q.push('nationality='+encodeURIComponent(nat));
    window.location.href='/countries/'+dest+'/'+(q.length?'?'+q.join('&'):'');
  });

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
      var hits=q?index.filter(function(it){
        return (it.title+' '+it.type+' '+(it.keywords||'')).toLowerCase().indexOf(q)>-1;
      }):[];
      if(!q){results.innerHTML='<p class="lead">Type a country, visa type or guide topic above to search the catalogue.</p>';return;}
      if(!hits.length){results.innerHTML='<p class="lead">No matches for “'+q+'”. Try a country name (e.g. Canada) or a purpose (e.g. student, work, tourist).</p>';return;}
      results.innerHTML='<p><strong>'+hits.length+' result'+(hits.length>1?'s':'')+'</strong> for “'+q+'”</p>'+
        '<div class="link-grid">'+hits.slice(0,120).map(function(it){
          return '<a href="'+it.url+'">'+it.title+'<br><small>'+it.type+'</small></a>';
        }).join('')+'</div>';
    }).catch(function(){results.innerHTML='<p>Search index could not be loaded. Browse <a href="/countries/">countries</a> or <a href="/visa-types/">visa types</a>.</p>';});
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
