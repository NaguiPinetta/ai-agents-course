import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { toCards } from '../src/lib/cards.js';
import config from '../course.config.js';
import { existsSync } from 'node:fs';

const course = join(import.meta.dirname, '../../course');
const summary = readFileSync(join(course, 'SUMMARY.md'), 'utf8');
const pages = [...summary.matchAll(/\]\(([^)]+\.md)\)/g)].map((m) => m[1]);
const lessons = pages.filter((p) => /\/\d+-\d+-[^/]+\.md$/.test(p));
const bag = (s) => (s.replace(/[*_`>#|\[\]()]/g, ' ').match(/[A-Za-z0-9]+/g) || []).map((w) => w.toLowerCase()).sort();

// SUMMARY lists only written pages; the full outline total lives in docs/outline.md
const outline = readFileSync(join(course, '../docs/outline.md'), 'utf8');
test(`outline has ${config.lessons} lessons`, () => assert.equal(+outline.match(/Total: (\d+) lessons/)[1], config.lessons));
test('summary links only pages that exist', () => assert.deepEqual(pages.filter((p) => !existsSync(join(course, p))), []));
// pages are written in waves; only the ones that exist are checked
const written = pages.filter((p) => existsSync(join(course, p)));

for (const p of written) {
	test(`cards keep every word: ${p}`, () => {
		const md = readFileSync(join(course, p), 'utf8');
		const { title, cards } = toCards(md, { video: 'x.mp4' });
		for (const c of cards) if (c.k === 'read') assert.ok(c.md.trim(), 'empty card');
		const expected = md.replace(/<details>\s*<summary>Video script<\/summary>[\s\S]*?<\/details>/, '').replace(/<\/?(details|summary)>/g, ' ').replace(/^# .*$/m, '').split('\n').reduce((a, l) => { const f = l.match(/^\s*(`{3,}|~{3,})/); if (f) a.fence = a.fence ? (f[1][0] === a.fence[0] && f[1].length >= a.fence.length ? null : a.fence) : f[1]; a.out.push(!a.fence && /^## /.test(l) ? '' : l); return a; }, { fence: null, out: [] }).out.join('\n').replace('Sources and further reading', '');
		const once = (txt) => { const seen = new Set(); return txt.split('\n').filter((l) => { if (!l.startsWith('|')) return true; if (seen.has(l)) return false; seen.add(l); return true; }).join('\n'); };
		// a long table repeats its header on each card; count it once
		const got = cards.map((c) => [c.md, c.ans, c.sources].filter(Boolean).join('\n')).join('\n');
		assert.deepEqual(bag(once(got)), bag(once(expected)));
		assert.ok(title);
	});
}

test('reading cards stay short', () => {
	let over = [];
	for (const p of lessons.filter((p) => existsSync(join(course, p)))) {
		const { cards } = toCards(readFileSync(join(course, p), 'utf8'));
		for (const c of cards) if (c.k === 'read') { const w = (c.md.match(/[A-Za-z0-9]+/g) || []).length; if (w > 260) over.push(`${p} "${c.title}" ${w}`); }
	}
	assert.deepEqual(over, []);
});

test('a heading inside a code block does not start a new card', () => {
	const { cards } = toCards('# T\n\n## One\n\n```md\n## Not a heading\ntext\n```\n\n## Two\n\nend');
	const hit = cards.filter((c) => (c.md || '').includes('Not a heading'));
	assert.equal(hit.length, 1);
	assert.equal((hit[0].md.match(/```/g) || []).length, 2);
});
