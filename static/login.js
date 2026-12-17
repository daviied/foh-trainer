const e = new URLSearchParams(location.search).get('e');
if (e) { document.getElementById(e === 'wait' ? 'wait' : 'e1').style.display = 'block'; history.replaceState(null, '', 'login'); }
