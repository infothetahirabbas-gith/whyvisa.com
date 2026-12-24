// WhyVisa.com — navigation, search, filters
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
  function closeDrawer(){if(drawer)drawer.classList.remove('open');if(scrim)scrim.classList.remove('open');}
  if(burger) burger.addEventListener('click',function(){drawer.classList.add('open');scrim.classList.add('open');});
  if(scrim) scrim.addEventListener('click',closeDrawer);
  var dClose=document.getElementById('drawerClose'); if(dClose) dClose.addEventListener('click',closeDrawer);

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
