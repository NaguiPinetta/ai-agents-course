// Everything course-specific that the app engine needs. The engine files read only this.
// To start a new course from this engine: copy app/, then edit this file.
export default {
	title: 'AI Agents',
	// lines of the pixel title on the home page (letters A–Z, digits and spaces)
	pixel: ['AI', 'AGENTS'],
	tagline: 'Harness engineering, from a loop by hand to an agent in production',
	// number of lessons the outline must have (checked by the tests)
	lessons: 95,
	// the section heading that becomes a writing card
	noteHeading: 'Use it at work',
	kitName: 'Work kit',
	kitLede: 'Each module adds one tool to your kit. Together with your harness document they describe an agent you can trust.',
	// folder the learner cloned the course into, for the "run it" box
	repoDir: 'ai-agents-course',
	// our other courses that are online; links to one that is not show as plain text
	coursesOnline: ['system-design-course', 'docker-course', 'api-design-course', 'security-course'],
	// localStorage key prefix (keeps two courses on one browser apart)
	storage: 'ag',
	// self-hosted Pyodide (copied into static/pyodide by scripts/sync.mjs)
	pyodide: 'pyodide/',
	cardTypes: [
		['Watch', 'A short video for the lesson.', 'w'],
		['Read', 'The key points, with the full lesson text one tap away.', 'r'],
		['Code', 'Write Python in the page. Run it, then Check it against hidden tests.', 't'],
		['Check it', 'Paste a tool definition, manifest, skill or trace; it is validated as you check.', 't'],
		['Try', 'Steps in your Dispatch copy, ending with python -m check.', 't'],
		['Check', 'The lesson questions, answer hidden until you ask.', 'c'],
		['At work', 'One action on your own agent, and a line for your harness document.', 'n']
	]
};
