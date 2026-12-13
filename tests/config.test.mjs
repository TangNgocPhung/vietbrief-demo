import test from 'node:test';
import assert from 'node:assert/strict';
import { sanitizeApiBase, resolveApiBase } from '../dist/config.js';

test('sanitizes remote API URLs and rejects unsafe schemes or credentials', () => {
  assert.equal(sanitizeApiBase('https://user-vietbrief-demo.hf.space/'), 'https://user-vietbrief-demo.hf.space');
  assert.equal(sanitizeApiBase('http://127.0.0.1:8765/'), 'http://127.0.0.1:8765');
  assert.equal(sanitizeApiBase('http://example.com', 'https:'), '');
  assert.equal(sanitizeApiBase('javascript:alert(1)', 'https:'), '');
  assert.equal(sanitizeApiBase('https://user:pass@example.hf.space'), '');
  assert.equal(sanitizeApiBase(''), '');
});

test('uses configured API base only on static hosts unless overridden via ?api=', () => {
  const configured = 'https://tangngocphung-vietbrief-demo.hf.space';
  assert.equal(
    resolveApiBase({ hostname: 'tangngocphung.github.io', configuredBase: configured }),
    configured,
  );
  assert.equal(
    resolveApiBase({ hostname: '127.0.0.1', protocol: 'http:', configuredBase: configured }),
    '',
  );
  assert.equal(
    resolveApiBase({ hostname: 'tangngocphung-vietbrief-demo.hf.space', configuredBase: configured }),
    '',
  );
  assert.equal(
    resolveApiBase({ hostname: 'ngocphung-nlp.static.hf.space', configuredBase: configured }),
    configured,
  );
  assert.equal(
    resolveApiBase({
      hostname: 'tangngocphung.github.io',
      search: '?api=https://other-demo.hf.space/',
      configuredBase: configured,
    }),
    'https://other-demo.hf.space',
  );
});
