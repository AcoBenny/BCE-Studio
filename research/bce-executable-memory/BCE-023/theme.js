;(()=>{
 const key='bce-theme';let dark=false;
 try{dark=sessionStorage.getItem(key)==='black'}catch{}
 const header=document.querySelector('header');if(!header)return;
 const button=document.createElement('button');button.type='button';button.className='theme-switch';
 function paint(){document.documentElement.dataset.theme=dark?'black':'sapphire';button.textContent=dark?'Sapphire Glass':'Pure Black';button.setAttribute('aria-pressed',String(dark));}
 button.addEventListener('click',()=>{dark=!dark;try{sessionStorage.setItem(key,dark?'black':'sapphire')}catch{}paint()});header.append(button);paint();
})();
