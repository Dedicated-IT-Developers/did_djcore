(() => {
  const parseArguments = (source) => {
    const args = [];
    let token = '';
    let quote = null;
    for (let i = 0; i < source.length; i += 1) {
      const character = source[i];
      if (quote) {
        if (character === quote && source[i - 1] !== '\\') quote = null;
        else token += character;
      } else if (character === '"' || character === "'") {
        quote = character;
      } else if (character === ',') {
        args.push(token.trim()); token = '';
      } else token += character;
    }
    if (token.trim() || source.trim()) args.push(token.trim());
    return args.map((value) => {
      if (value === 'true') return true;
      if (value === 'false') return false;
      if (value === 'null') return null;
      if (/^-?\d+(\.\d+)?$/.test(value)) return Number(value);
      return value;
    });
  };

  const dispatch = (expression, element) => {
    expression.split(';').map((part) => part.trim()).filter(Boolean).forEach((call) => {
      const match = /^([A-Za-z_$][\w$]*)\s*\((.*)\)$/.exec(call);
      if (!match || typeof window[match[1]] !== 'function') return;
      window[match[1]](...parseArguments(match[2]), element);
    });
  };

  document.addEventListener('click', (event) => {
    const element = event.target.closest('[data-csp-navigate], [data-csp-click]');
    if (!element) return;
    if (element.dataset.cspNavigate) window.location.assign(element.dataset.cspNavigate);
    else dispatch(element.dataset.cspClick, element);
  });

  document.addEventListener('keydown', (event) => {
    const element = event.target.closest('[data-csp-keydown]');
    if (!element) return;
    if ((event.key === 'Enter' || event.key === ' ') && element.dataset.cspClick) {
      event.preventDefault();
      dispatch(element.dataset.cspClick, element);
    }
  });

  document.addEventListener('change', (event) => {
    const element = event.target.closest('[data-csp-change]');
    if (!element) return;
    if (element.dataset.cspChange.includes('toggleTheme') && typeof window.toggleTheme === 'function') {
      const current = document.documentElement.getAttribute('data-theme') || 'light';
      if (element.value !== current) window.toggleTheme();
    }
  });
})();
