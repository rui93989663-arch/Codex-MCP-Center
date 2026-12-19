// Browser half of dsh-mcp-ecosystem-hub: registers the "MCP 生态中枢" /
// "MCP Ecosystem Hub" page inside DeepSeek Harness Settings.
//
// Zero build step: hand-written in DSH's lazy-CJS module loader protocol.
// Renders the offline Probe Station + Multi-Agent Ecosystem Hub app inside a
// same-origin iframe (`/mcp-ecosystem-hub/app`) and bridges standard MCP App
// `postMessage` JSON-RPC (`ui/initialize`, `tools/call`) to the host plugin's
// loopback `/mcp-ecosystem-hub/rpc` endpoint.
window.__ModuleLoader__.load({
  id: 'dsh-mcp-ecosystem-hub',
  factory: (require) => {
    var module = { exports: {} };
    var exports = module.exports;

    var react = require('react');
    var h = react.createElement;
    var useEffect = react.useEffect;
    var useRef = react.useRef;
    var useState = react.useState;

    var NS = 'dsh-mcp-ecosystem-hub';
    var SECTION_ID = 'mcp-ecosystem-hub';
    var API_PREFIX = '/mcp-ecosystem-hub';

    var DICT = {
      zh: {
        nav: 'MCP 生态中枢',
        title: 'MCP 生态中枢',
        subtitle: '跨 Agent 管理 Codex / Antigravity / Claude Code / DSH 的 MCP、Skills、规则与上下文总账',
        reload: '重新加载',
        openTab: '新标签打开',
        loading: '正在启动本地生态中枢引擎…',
        failed: '无法连接本地 MCP 生态中枢后端，请确认本机已安装 Python 3 并重试。',
      },
      en: {
        nav: 'MCP Ecosystem Hub',
        title: 'MCP Ecosystem Hub',
        subtitle: 'Manage MCP servers, Skills, rules, hooks and context ledgers across Codex, Antigravity, Claude Code and DSH',
        reload: 'Reload',
        openTab: 'Open in tab',
        loading: 'Starting local Ecosystem Hub backend...',
        failed: 'Unable to reach local MCP Ecosystem Hub backend. Ensure Python 3 is available and retry.',
      },
    };

    var localeRef = { current: 'zh' };

    function activeLocaleId(localeService) {
      if (!localeService || typeof localeService.getLocale !== 'function') return '';
      try {
        var snap = localeService.getLocale();
        if (snap && typeof snap.active === 'string') return snap.active;
        if (snap && typeof snap.id === 'string') return snap.id;
      } catch {
        // ignore
      }
      return '';
    }

    function t(key) {
      var lang = localeRef.current === 'en' ? 'en' : 'zh';
      return (DICT[lang] && DICT[lang][key]) || DICT.zh[key] || key;
    }

    function installStyles() {
      if (typeof document === 'undefined' || document.getElementById('dsh-meh-style')) return;
      var style = document.createElement('style');
      style.id = 'dsh-meh-style';
      style.textContent =
        '.dsh-meh-wrap{display:flex;flex-direction:column;height:calc(100vh - 110px);min-height:560px;gap:10px}' +
        '.dsh-meh-bar{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;padding:2px 0}' +
        '.dsh-meh-head{display:flex;flex-direction:column;gap:2px;min-width:0}' +
        '.dsh-meh-title{font-size:15px;font-weight:600;margin:0}' +
        '.dsh-meh-sub{font-size:12px;opacity:.72;margin:0}' +
        '.dsh-meh-acts{display:flex;align-items:center;gap:8px;flex:none}' +
        '.dsh-meh-btn{padding:5px 10px;border-radius:8px;border:1px solid currentColor;background:transparent;color:inherit;font-size:12px;cursor:pointer;text-decoration:none;opacity:.88}' +
        '.dsh-meh-btn:hover{opacity:1}' +
        '.dsh-meh-frame{flex:1;width:100%;min-height:480px;border:1px solid rgba(128,128,128,.25);border-radius:12px;background:#0c1117}' +
        '.dsh-meh-err{padding:14px 16px;border-radius:10px;border:1px solid rgba(255,146,135,.5);font-size:13px}';
      document.head.appendChild(style);
    }

    function NavIcon() {
      return h(
        'svg',
        {
          width: 16,
          height: 16,
          viewBox: '0 0 100 100',
          fill: 'none',
          stroke: 'currentColor',
          strokeWidth: 9,
          strokeLinecap: 'round',
          strokeLinejoin: 'round',
          'aria-hidden': 'true',
        },
        h('path', { d: 'M73 29 51 16 21 33V67L51 84 73 71' }),
        h('path', { d: 'M38 40 52 50 38 60M54 50H78' }),
        h('circle', { cx: 79, cy: 50, r: 7, fill: 'none' }),
      );
    }

    function HubPage() {
      var frameRef = useRef(null);
      var reloadState = useState(0);
      var reloadKey = reloadState[0];
      var setReloadKey = reloadState[1];
      var errState = useState('');
      var errText = errState[0];
      var setErrText = errState[1];

      useEffect(function () {
        var alive = true;
        fetch(API_PREFIX + '/health', { cache: 'no-store' })
          .then(function (r) {
            if (!r.ok) throw new Error('HTTP ' + r.status);
            return r.json();
          })
          .then(function (info) {
            if (alive && (!info || !info.ok)) setErrText(t('failed'));
            else if (alive) setErrText('');
          })
          .catch(function () {
            if (alive) setErrText(t('failed'));
          });
        return function () {
          alive = false;
        };
      }, [reloadKey]);

      useEffect(function () {
        function onMessage(event) {
          var frame = frameRef.current;
          if (!frame || event.source !== frame.contentWindow) return;
          if (typeof window !== 'undefined' && event.origin !== window.location.origin) return;
          var msg = event.data;
          if (!msg || msg.jsonrpc !== '2.0' || typeof msg.method !== 'string') return;
          // Ignore notifications without id (e.g. ui/notifications/initialized)
          if (msg.id === undefined || msg.id === null) return;

          fetch(API_PREFIX + '/rpc', {
            method: 'POST',
            headers: { 'content-type': 'application/json' },
            body: JSON.stringify({
              jsonrpc: '2.0',
              id: msg.id,
              method: msg.method,
              params: msg.params || {},
            }),
          })
            .then(function (r) {
              return r.json();
            })
            .then(function (payload) {
              if (frameRef.current && frameRef.current.contentWindow) {
                frameRef.current.contentWindow.postMessage(payload, window.location.origin);
              }
            })
            .catch(function (err) {
              if (frameRef.current && frameRef.current.contentWindow) {
                frameRef.current.contentWindow.postMessage(
                  {
                    jsonrpc: '2.0',
                    id: msg.id,
                    error: { code: -32603, message: String((err && err.message) || err) },
                  },
                  window.location.origin,
                );
              }
            });
        }

        window.addEventListener('message', onMessage);
        return function () {
          window.removeEventListener('message', onMessage);
        };
      }, []);

      return h(
        'div',
        { className: 'dsh-meh-wrap' },
        h(
          'div',
          { className: 'dsh-meh-bar' },
          h(
            'div',
            { className: 'dsh-meh-head' },
            h('h2', { className: 'dsh-meh-title' }, t('title')),
            h('p', { className: 'dsh-meh-sub' }, t('subtitle')),
          ),
          h(
            'div',
            { className: 'dsh-meh-acts' },
            h(
              'button',
              {
                type: 'button',
                className: 'dsh-meh-btn',
                onClick: function () {
                  setReloadKey(function (n) {
                    return n + 1;
                  });
                },
              },
              t('reload'),
            ),
            h(
              'a',
              {
                className: 'dsh-meh-btn',
                href: API_PREFIX + '/app',
                target: '_blank',
                rel: 'noopener noreferrer',
              },
              t('openTab'),
            ),
          ),
        ),
        errText ? h('div', { className: 'dsh-meh-err', role: 'alert' }, errText) : null,
        h('iframe', {
          key: reloadKey,
          ref: frameRef,
          className: 'dsh-meh-frame',
          src: API_PREFIX + '/app?v=' + reloadKey,
          title: t('title'),
        }),
      );
    }

    exports.name = NS;
    exports.inject = ['slots'];

    exports.apply = function apply(ctx) {
      installStyles();

      var locale = typeof ctx.get === 'function' ? ctx.get('locale') : undefined;
      if (locale && typeof locale.register === 'function') {
        ctx.effect(
          function () {
            return locale.register(NS, { zh: DICT.zh, en: DICT.en });
          },
          NS + ': dictionaries',
        );
        try {
          var syncLocale = function () {
            localeRef.current = activeLocaleId(locale) === 'en' ? 'en' : 'zh';
          };
          syncLocale();
          if (typeof locale.subscribe === 'function') {
            ctx.effect(function () {
              return locale.subscribe(syncLocale);
            }, NS + ': locale mirror');
          }
        } catch {
          // fallback to default zh
        }
      }

      var slots = ctx.slots;
      if (!slots) {
        throw new Error('[' + NS + '] slots service is unavailable');
      }

      ctx.effect(function () {
        return slots.inject('settings.section', function () {
          return slots.register(
            {
              name: 'settings.section',
              id: SECTION_ID,
              order: 36,
              label: function () {
                return t('nav');
              },
            },
            HubPage,
          );
        });
      }, NS + ': settings section');

      try {
        ctx.effect(function () {
          return slots.inject('settings.section.icon', function () {
            return slots.register({ name: 'settings.section.icon', id: SECTION_ID }, NavIcon);
          });
        }, NS + ': settings nav icon');
      } catch {
        // older shells without settings.section.icon fall back gracefully
      }
    };

    return module.exports;
  },
});
