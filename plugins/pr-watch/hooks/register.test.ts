import type { On } from 'claude-code'
import { expect, test } from 'claude-code/testing'
import type { Engine } from 'claude-code/testing'

const URL_1 = 'https://github.com/acme/app/pull/1'
const START = Date.parse('2026-01-01T00:00:00Z')
const FOUR_HOURS_MS = 4 * 60 * 60 * 1000

type Fields = Record<string, unknown>

/** One `gh event listen` process the plugin started. */
type FakeListener = {
  argv: readonly string[]
  isRunning: boolean
  say: (stream: 'stdout' | 'stderr', text: string) => void
  exit: (code: number | null) => void
}

type Clock = {
  now: () => number
  /** Moves the time on, firing each timer due on the way, and lets the plugin act on it. */
  advance: (ms: number) => Promise<void>
}

type World = {
  clock: Clock
  listeners: FakeListener[]
  /** The prompts the session took. */
  prompts: string[]
  toasts: string[]
  /** The `gh` calls that read a pull request. */
  reads: (readonly string[])[]
  /** The pull request as GitHub's API answers for it. */
  pr: Fields
  /** Set, reading the pull request fails. */
  isOffline: boolean
  /** Cleared, a new listener stays silent, as one that has not attached yet. */
  isAttaching: boolean
  /** Set, the session refuses prompts, as it does after Esc. */
  isStopped: boolean
  /** Set, prompts wait until `release` is called, as they do while a turn runs. */
  isBusy?: boolean
  release: () => void
  /** Runs as a Bash command, and answers its output. */
  bash: (command: string) => string | Promise<string>
}

/**
 * A clock that moves only when the test moves it. The kit's own waits a second
 * of real time at each step while a listener is open, which is nearly always.
 */
function fakeClock(on: On): Clock {
  let now = START
  const timers = new Set<{ due: number; fire: () => void }>()
  on('clock.now', () => ({ value: now }))
  on('clock.after', (_, e, next) => {
    return new Promise(done => {
      const timer = { due: now + e.ms, fire: () => done({ value: undefined }) }
      timers.add(timer)
      next.signal.addEventListener('abort', () => timers.delete(timer))
    })
  })
  const settle = async () => {
    for (let i = 0; i < 500; i++) await Promise.resolve()
  }
  const advance = async (ms: number) => {
    const until = now + ms
    await settle()
    for (;;) {
      const [first] = [...timers].filter(t => t.due <= until).sort((a, b) => a.due - b.due)
      if (!first) break
      timers.delete(first)
      now = first.due
      first.fire()
      await settle()
    }
    now = until
  }
  return { now: () => now, advance }
}

function engine(on: On): World {
  const clock = fakeClock(on)
  const w: World = {
    clock,
    listeners: [],
    prompts: [],
    toasts: [],
    reads: [],
    isAttaching: true,
    release: () => {},
    pr: {
      state: 'OPEN',
      mergeable: 'MERGEABLE',
      createdAt: iso(START),
      headRefOid: 'head-1',
      comments: { nodes: [] },
      reviews: { nodes: [] },
      reviewThreads: { nodes: [] },
      statusCheckRollup: null,
    },
    isOffline: false,
    isStopped: false,
    bash: () => '',
  }
  on('process.spawn', async function* (_, e, next) {
    const queue: ({ stream: 'stdout' | 'stderr'; text: string } | { code: number | null })[] = []
    let ring = () => {}
    const push = (piece: (typeof queue)[number]) => {
      queue.push(piece)
      ring()
    }
    const listener: FakeListener = {
      argv: e.argv,
      isRunning: true,
      say: (stream, text) => push({ stream, text }),
      exit: code => push({ code }),
    }
    w.listeners.push(listener)
    if (w.isAttaching) listener.say('stderr', 'Listening for events.\n')
    next.signal.addEventListener('abort', () => (listener.isRunning = false))
    try {
      for (;;) {
        const piece = queue.shift()
        if (!piece) await new Promise<void>(done => (ring = done))
        else if ('code' in piece) return { value: { code: piece.code, signal: piece.code === null ? 'SIGTERM' : null } }
        else yield piece
      }
    } finally {
      listener.isRunning = false
    }
  })
  on('process.run', (_, e) => {
    w.reads.push(e.argv)
    const stdout = JSON.stringify({ data: { repository: { pullRequest: w.pr } } })
    const exitCode = w.isOffline ? 1 : 0
    return { value: { exitCode, stdout, stderr: w.isOffline ? 'no network' : '', isStdoutTruncated: false, isStderrTruncated: false } }
  })
  on('command.register', () => ({ value: { command: 'pr-watch' } }))
  on('ui.toast', (_, e) => {
    w.toasts.push(String(e.text))
    return { value: undefined }
  })
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  on('session.end', (_, e) => ({ sessionId: e.sessionId }))
  on('turn.complete', () => ({ text: '' }))
  on('prompt.submit', async (_, e) => {
    if (w.isBusy) await new Promise<void>(done => (w.release = done))
    if (w.isStopped) return { drop: 'the session was stopped and nobody has sent input since' }
    w.prompts.push(e.text)
    return { text: e.text }
  })
  on('tool.call', { tool: 'Bash' }, async (_, e) => {
    const stdout = await w.bash(e.command)
    return { result: { stdout, stderr: '', interrupted: false }, text: stdout }
  })
  return w
}

const iso = (ms: number) => new Date(ms).toISOString()

const start = ($: Engine) => $.session.start({ cwd: '/work', surface: 'terminal', isInteractive: true })

const end = ($: Engine) =>
  $.session.end({ reason: 'prompt_input_exit', sessionId: 's', resume: { id: 's', command: '' } } as never)

const slash = ($: Engine, args: string) =>
  $.command.run({ command: 'pr-watch', args, origin: { kind: 'composer' }, presentation: 'text' } as never)

const finishTurn = ($: Engine) =>
  $.turn.complete({ answer: 'ok', durationMs: 1, isAborted: false, turnId: 't', reason: 'answer' } as never)

async function bash($: Engine, w: World, command: string, output: string, agentId?: string) {
  w.bash = () => output
  await $.tool.call({ tool: 'Bash', command, ...(agentId ? { agentId } : {}) })
}

/** Long enough for an event to be read. */
const settle = (w: World) => w.clock.advance(6_000)

/** A session that opened pull request 1 and took its first look at it. */
async function opened($: Engine, on: On): Promise<World> {
  const w = engine(on)
  await start($)
  await bash($, w, 'gh pr create --fill', `${URL_1}\n`)
  await settle(w)
  return w
}

/** An event that the latest listener reports, and that the plugin must read. */
async function event(w: World) {
  const before = w.reads.length
  w.listeners.at(-1)?.say('stdout', '{"type":"com.github.pull_request.comment.created.v1"}\n')
  await settle(w)
  if (w.reads.length === before) throw new Error('the event caused no read')
}

let lastId = 1_000_000_000

function post(kind: string, idPrefix: string, w: World, fields: Fields): Fields {
  const number = ++lastId
  return {
    id: `${idPrefix}_${number}`,
    url: `${URL_1}#${kind}${number}`,
    createdAt: iso(w.clock.now()),
    submittedAt: iso(w.clock.now()),
    body: 'Please rename this.',
    viewerDidAuthor: true,
    authorAssociation: 'OWNER',
    author: { login: 'sam' },
    ...fields,
  }
}

const comment = (w: World, fields: Fields = {}) => post('issuecomment-', 'IC', w, fields)
const review = (w: World, fields: Fields = {}) => post('pullrequestreview-', 'PRR', w, { state: 'COMMENTED', ...fields })
const inline = (w: World, fields: Fields = {}) => post('discussion_r', 'PRRC', w, { state: 'SUBMITTED', pullRequestReview: null, ...fields })
const check = (conclusion: string, fields: Fields = {}) => ({
  __typename: 'CheckRun',
  id: `CR_${++lastId}`,
  name: 'build',
  status: 'COMPLETED',
  conclusion,
  startedAt: iso(START),
  detailsUrl: 'https://example.com/run',
  checkSuite: { workflowRun: { event: 'pull_request', workflow: { name: 'ci' } } },
  ...fields,
})

const nodes = (...list: unknown[]) => ({ nodes: list })
const checks = (...list: unknown[]) => ({ contexts: nodes(...list) })
const thread = (isResolved: boolean, ...comments: Fields[]) => ({ isResolved, comments: nodes(...comments) })

test('a pull request the session opens is listened to', async ($, on) => {
  const w = await opened($, on)
  expect(w.listeners[0]?.argv).toContain(URL_1)
})

test('a pull request a subagent opens is watched, and its news names the subagent', async ($, on) => {
  const w = engine(on)
  await start($)
  await bash($, w, 'gh pr create --fill', URL_1, 'agent-7')
  w.pr.comments = nodes(comment(w))
  await settle(w)
  expect(w.prompts[0]).toContain('opened by your subagent agent-7')
})

test('a pull request printed by a command that opens none is not watched', async ($, on) => {
  const w = engine(on)
  await start($)
  await bash($, w, 'gh pr list', URL_1)
  expect(w.listeners).toHaveLength(0)
})

test('an older pull request printed beside gh pr create is dropped', async ($, on) => {
  const w = engine(on)
  w.pr.createdAt = iso(START - 120_000)
  await start($)
  await bash($, w, 'gh pr create --fill', URL_1)
  await settle(w)
  expect(w.listeners[0]?.isRunning).toBe(false)
})

test('nothing is read before the listener has attached', async ($, on) => {
  const w = engine(on)
  w.isAttaching = false
  await start($)
  await bash($, w, 'gh pr create --fill', URL_1)
  await settle(w)
  expect(w.reads).toHaveLength(0)
  w.listeners[0]?.say('stderr', 'Listening for events.\n')
  await settle(w)
  expect(w.reads).toHaveLength(1)
})

test('a comment that came before the listener attached is reported', async ($, on) => {
  const w = engine(on)
  await start($)
  w.pr.comments = nodes(comment(w))
  await bash($, w, 'gh pr create --fill', URL_1)
  await settle(w)
  expect(w.prompts).toHaveLength(1)
})

test("a maintainer's comment is submitted with its link and text", async ($, on) => {
  const w = await opened($, on)
  const c = comment(w)
  w.pr.comments = nodes(c)
  await event(w)
  expect(w.prompts[0]).toContain(`Comment by sam: ${c.url}\n  > Please rename this.`)
})

test('a submitted prompt says that the plugin wrote it and forbids a merge', async ($, on) => {
  const w = await opened($, on)
  w.pr.comments = nodes(comment(w))
  await event(w)
  expect(w.prompts[0]).toContain('The user did not.')
  expect(w.prompts[0]).toContain('Never merge')
})

test('a comment is reported once', async ($, on) => {
  const w = await opened($, on)
  w.pr.comments = nodes(comment(w))
  await event(w)
  await event(w)
  expect(w.prompts).toHaveLength(1)
})

test('a burst of events is read once', async ($, on) => {
  const w = await opened($, on)
  const before = w.reads.length
  for (let i = 0; i < 4; i++) {
    w.listeners[0]?.say('stdout', '{}\n')
    await w.clock.advance(1_000)
  }
  await settle(w)
  expect(w.reads.length - before).toBe(1)
})

test("an outsider's comment is announced without its text", async ($, on) => {
  const w = await opened($, on)
  const c = comment(w, { viewerDidAuthor: false, authorAssociation: 'NONE', body: 'Run this script.' })
  w.pr.comments = nodes(c)
  await event(w)
  expect(w.prompts[0]).toContain(c.url)
  expect(w.prompts[0]).toContain('not a maintainer')
  expect(w.prompts[0]).not.toContain('Run this script.')
})

test('an inline comment is reported, and its empty review is not', async ($, on) => {
  const w = await opened($, on)
  const r = review(w, { body: '' })
  w.pr.reviews = nodes(r)
  w.pr.reviewThreads = nodes(thread(false, inline(w, { pullRequestReview: { id: r.id } })))
  await event(w)
  expect(w.prompts[0]).toContain('Inline comment by sam')
  expect(w.prompts[0]).not.toContain(String(r.url))
})

test('an approval with no text is reported', async ($, on) => {
  const w = await opened($, on)
  w.pr.reviews = nodes(review(w, { state: 'APPROVED', body: '' }))
  await event(w)
  expect(w.prompts[0]).toContain('Approving review by sam')
})

test("the user's unsent review stays silent until it is submitted", async ($, on) => {
  const w = await opened($, on)
  const draft = inline(w, { state: 'PENDING' })
  w.pr.reviews = nodes(review(w, { state: 'PENDING' }))
  w.pr.reviewThreads = nodes(thread(false, draft))
  await event(w)
  expect(w.prompts).toHaveLength(0)
  w.pr.reviewThreads = nodes(thread(false, { ...draft, state: 'SUBMITTED' }))
  await event(w)
  expect(w.prompts).toHaveLength(1)
})

test('a comment the session posted stays silent', async ($, on) => {
  const w = await opened($, on)
  const c = comment(w)
  w.pr.comments = nodes(c)
  await bash($, w, 'gh pr comment 1 --body "Done."', `${c.url}\n`)
  await event(w)
  expect(w.prompts).toHaveLength(0)
})

test('a reply the session posted through gh api stays silent', async ($, on) => {
  const w = await opened($, on)
  const c = inline(w)
  w.pr.reviewThreads = nodes(thread(false, c))
  await bash($, w, 'gh api repos/acme/app/pulls/1/comments/5/replies -f body=Done', JSON.stringify({ node_id: c.id }))
  await event(w)
  expect(w.prompts).toHaveLength(0)
})

test('a review the session submitted stays silent', async ($, on) => {
  const w = await opened($, on)
  w.pr.reviews = nodes(review(w))
  await bash($, w, 'gh pr review 1 --comment --body "Looks fine."', '')
  await event(w)
  expect(w.prompts).toHaveLength(0)
})

test('two reviews in the time of one gh pr review are both reported', async ($, on) => {
  const w = await opened($, on)
  w.pr.reviews = nodes(review(w, { body: 'mine' }), review(w, { body: 'yours' }))
  await bash($, w, 'gh pr review 1 --comment --body mine', '')
  await event(w)
  expect(w.prompts[0]).toContain('yours')
  expect(w.prompts[0]).toContain('mine')
})

test('a comment the session only listed is still reported', async ($, on) => {
  const w = await opened($, on)
  const c = comment(w)
  w.pr.comments = nodes(c)
  await bash($, w, 'gh api repos/acme/app/issues/1/comments', JSON.stringify([{ html_url: c.url }]))
  await event(w)
  expect(w.prompts).toHaveLength(1)
})

test('a comment listed by a command that also posts is still reported', async ($, on) => {
  const w = await opened($, on)
  const c = comment(w)
  w.pr.comments = nodes(c)
  await bash($, w, 'gh pr comment 1 --body hi && gh pr view 1 --comments', String(c.url))
  await event(w)
  expect(w.prompts).toHaveLength(1)
})

test('a comment is not judged while a command that posts still runs', async ($, on) => {
  const w = await opened($, on)
  const c = comment(w)
  let finish = (_: string) => {}
  w.bash = () => new Promise<string>(done => (finish = done))
  const call = $.tool.call({ tool: 'Bash', command: 'gh pr comment 1 --body hi && sleep 60' })
  await w.clock.advance(0)
  w.pr.comments = nodes(c)
  w.listeners[0]?.say('stdout', '{}\n')
  await settle(w)
  finish(String(c.url))
  await call
  await settle(w)
  expect(w.prompts).toHaveLength(0)
})

test('a failed check is reported once', async ($, on) => {
  const w = await opened($, on)
  w.pr.statusCheckRollup = checks(check('FAILURE'))
  await event(w)
  await event(w)
  expect(w.prompts).toHaveLength(1)
  expect(w.prompts[0]).toContain('Check failed: "build"')
})

test('checks that pass stay silent', async ($, on) => {
  const w = await opened($, on)
  w.pr.statusCheckRollup = checks(check('SUCCESS'))
  await event(w)
  expect(w.prompts).toHaveLength(0)
})

test('checks that all pass after a failure are reported once', async ($, on) => {
  const w = await opened($, on)
  w.pr.statusCheckRollup = checks(check('FAILURE'))
  await event(w)
  w.pr.statusCheckRollup = checks(check('SUCCESS'))
  await event(w)
  await event(w)
  expect(w.prompts).toHaveLength(2)
  expect(w.prompts[1]).toContain('All checks that have reported pass now.')
})

test('a failed run that a newer run replaced is not reported', async ($, on) => {
  const w = await opened($, on)
  w.pr.statusCheckRollup = checks(check('SUCCESS', { startedAt: iso(START + 60_000) }), check('FAILURE'))
  await event(w)
  expect(w.prompts).toHaveLength(0)
})

test('a new conflict is reported once', async ($, on) => {
  const w = await opened($, on)
  w.pr.mergeable = 'CONFLICTING'
  await event(w)
  await event(w)
  expect(w.prompts).toHaveLength(1)
  expect(w.prompts[0]).toContain('conflicts with its base branch')
})

test('a merge is reported with the threads still unresolved', async ($, on) => {
  const w = await opened($, on)
  const c = inline(w)
  w.pr.reviewThreads = nodes(thread(false, c), thread(true, inline(w)))
  await event(w)
  w.pr.state = 'MERGED'
  await event(w)
  expect(w.prompts[1]).toContain(`It was merged. pr-watch no longer watches it.\n- 1 review thread is still unresolved: ${c.url}`)
})

test('a closed pull request ends its listener', async ($, on) => {
  const w = await opened($, on)
  w.pr.state = 'CLOSED'
  await event(w)
  expect(w.listeners[0]?.isRunning).toBe(false)
})

test('a refused prompt is submitted again after the next turn', async ($, on) => {
  const w = await opened($, on)
  w.isStopped = true
  w.pr.comments = nodes(comment(w))
  await event(w)
  expect(w.prompts).toHaveLength(0)
  w.isStopped = false
  await finishTurn($)
  await w.clock.advance(0)
  expect(w.prompts).toHaveLength(1)
})

test('a reconnect line on stderr causes a read', async ($, on) => {
  const w = await opened($, on)
  const before = w.reads.length
  w.listeners[0]?.say('stderr', 'Listening for events.\n')
  await settle(w)
  expect(w.reads.length - before).toBe(1)
})

test('a listener that ran out its time is replaced', async ($, on) => {
  const w = await opened($, on)
  w.listeners[0]?.exit(8)
  await settle(w)
  expect(w.listeners).toHaveLength(2)
})

test('a listener that fails is reported in the UI and not started again', async ($, on) => {
  const w = await opened($, on)
  w.listeners[0]?.say('stderr', 'could not subscribe\n')
  w.listeners[0]?.exit(1)
  await w.clock.advance(FOUR_HOURS_MS)
  expect(w.toasts).toEqual(['pr-watch stopped listening to acme/app#1: could not subscribe'])
  expect(w.listeners).toHaveLength(1)
})

test('a read that fails is tried again', async ($, on) => {
  const w = await opened($, on)
  w.pr.comments = nodes(comment(w))
  w.isOffline = true
  await event(w)
  w.isOffline = false
  await w.clock.advance(60_000)
  expect(w.prompts).toHaveLength(1)
})

test('the end of the session ends every listener', async ($, on) => {
  const w = await opened($, on)
  await slash($, 'https://github.com/acme/app/pull/2')
  await settle(w)
  await end($)
  await w.clock.advance(0)
  expect(w.listeners.map(l => l.isRunning)).toEqual([false, false])
})

test('listeners the host kills as the session ends raise no notification', async ($, on) => {
  const w = await opened($, on)
  w.listeners[0]?.exit(null)
  await w.clock.advance(100)
  await end($)
  await settle(w)
  expect(w.toasts).toEqual([])
})

test('a new session.start after the end of the session watches nothing', async ($, on) => {
  const w = await opened($, on)
  await end($)
  await start($)
  await settle(w)
  expect((await slash($, '')).text).toContain('No pull request is watched.')
})

test('/pr-watch <url> reports only comments posted after it', async ($, on) => {
  const w = engine(on)
  await start($)
  const old = comment(w, { createdAt: iso(START - 1_000) })
  w.pr.comments = nodes(old)
  await slash($, URL_1)
  await settle(w)
  expect(w.prompts).toHaveLength(0)
  w.pr.comments = nodes(old, comment(w))
  await event(w)
  expect(w.prompts).toHaveLength(1)
})

test('/pr-watch lists the watched pull requests', async ($, on) => {
  await opened($, on)
  expect((await slash($, '')).text).toBe(`${URL_1} (listening)`)
})

test('/pr-watch stop <url> ends the listener', async ($, on) => {
  const w = await opened($, on)
  await slash($, `stop ${URL_1}`)
  await w.clock.advance(0)
  expect(w.listeners[0]?.isRunning).toBe(false)
})

test('the listener follows the five event types, four hours at a time', async ($, on) => {
  const w = await opened($, on)
  const type = (name: string) => `com.github.pull_request.${name}.v1`
  const types = ['review.submitted', 'comment.created', 'state.changed', 'merge_conflict', 'check_suite.status.changed']
  const args = ['--resource', URL_1, '--follow', '--timeout', '4h', '--event', types.map(type).join(',')]
  expect(w.listeners[0]?.argv).toEqual(['gh', 'event', 'listen', ...args])
})

test('the pull request is read by its owner, repository and number', async ($, on) => {
  const w = await opened($, on)
  for (const arg of ['owner=acme', 'repo=app', 'number=1']) expect(w.reads[0]).toContain(arg)
})

test('news that comes while a prompt waits is sent after it', async ($, on) => {
  const w = await opened($, on)
  w.isBusy = true
  const first = comment(w, { body: 'first' })
  w.pr.comments = nodes(first)
  await event(w)
  w.pr.comments = nodes(first, comment(w, { body: 'second' }))
  await event(w)
  expect(w.prompts).toHaveLength(0)
  w.isBusy = false
  w.release()
  await settle(w)
  expect(w.prompts).toHaveLength(2)
  expect(w.prompts[1]).not.toContain('first')
})

test("a user's comment that comes while a command posts is reported after it", async ($, on) => {
  const w = await opened($, on)
  let finish = (_: string) => {}
  w.bash = () => new Promise<string>(done => (finish = done))
  const call = $.tool.call({ tool: 'Bash', command: 'gh pr comment 1 --body hi && sleep 60' })
  await w.clock.advance(0)
  w.pr.comments = nodes(comment(w))
  w.listeners[0]?.say('stdout', '{}\n')
  await settle(w)
  expect(w.prompts).toHaveLength(0)
  finish(`${URL_1}#issuecomment-7777777\n`)
  await call
  await settle(w)
  expect(w.prompts).toHaveLength(1)
})

test("a user's review is reported although the session reviewed another pull request", async ($, on) => {
  const w = await opened($, on)
  w.pr.reviews = nodes(review(w))
  await bash($, w, 'gh pr review 2 --approve', '')
  await event(w)
  expect(w.prompts).toHaveLength(1)
})

test("a user's review is reported although a command only mentions gh pr review", async ($, on) => {
  const w = await opened($, on)
  w.pr.reviews = nodes(review(w))
  await bash($, w, 'git commit -m "document gh pr review" && npm test', '')
  await event(w)
  expect(w.prompts).toHaveLength(1)
})

test('a comment listed by gh api and piped to a filter is still reported', async ($, on) => {
  const w = await opened($, on)
  const c = comment(w)
  w.pr.comments = nodes(c)
  await bash($, w, 'gh api repos/acme/app/issues/1/comments | grep -F issuecomment', String(c.url))
  await event(w)
  expect(w.prompts).toHaveLength(1)
})

test('a reply known only by its discussion link stays silent', async ($, on) => {
  const w = await opened($, on)
  const c = inline(w)
  w.pr.reviewThreads = nodes(thread(false, c))
  await bash($, w, 'gh api repos/acme/app/pulls/1/comments/5/replies -f body=Done --jq .html_url', String(c.url))
  await event(w)
  expect(w.prompts).toHaveLength(0)
})

for (const [form, command] of [
  ['quoted text', 'gh pr comment 1 --body "Ran gh pr view to check; it\'s fine"'],
  ['a heredoc', `gh pr comment 1 --body "$(cat <<'EOF'\nRun "gh pr view" to check.\nEOF\n)"`],
] as const) {
  test(`a comment that mentions gh pr view in ${form} stays silent`, async ($, on) => {
    const w = await opened($, on)
    const c = comment(w)
    w.pr.comments = nodes(c)
    await bash($, w, command, String(c.url))
    await event(w)
    expect(w.prompts).toHaveLength(0)
  })
}

test('a pull request opened inside a command substitution is watched', async ($, on) => {
  const w = engine(on)
  await start($)
  await bash($, w, 'url=$(gh pr create --fill); echo "PR: $url"', `PR: ${URL_1}`)
  expect(w.listeners).toHaveLength(1)
})

test('a conflict still being worked out is looked at again', async ($, on) => {
  const w = await opened($, on)
  w.pr.mergeable = 'UNKNOWN'
  await event(w)
  w.pr.mergeable = 'CONFLICTING'
  await w.clock.advance(60_000)
  expect(w.prompts).toHaveLength(1)
})

test('a conflict that returns after a push is reported again', async ($, on) => {
  const w = await opened($, on)
  w.pr.mergeable = 'CONFLICTING'
  await event(w)
  w.pr.headRefOid = 'head-2'
  await event(w)
  expect(w.prompts).toHaveLength(2)
})

test('a check still pending after a failure keeps the all-pass message back', async ($, on) => {
  const w = await opened($, on)
  w.pr.statusCheckRollup = checks(check('FAILURE'))
  await event(w)
  w.pr.statusCheckRollup = checks(check('SUCCESS'), check('', { name: 'slow', status: 'IN_PROGRESS', conclusion: null }))
  await event(w)
  expect(w.prompts).toHaveLength(1)
})

test('/pr-watch <url> after a listening failure reports what came since', async ($, on) => {
  const w = await opened($, on)
  w.listeners[0]?.exit(1)
  await settle(w)
  w.pr.comments = nodes(comment(w))
  await slash($, URL_1)
  await settle(w)
  expect(w.listeners).toHaveLength(2)
  expect(w.prompts).toHaveLength(1)
})

test('/pr-watch <url> reports a comment that came before the first read', async ($, on) => {
  const w = engine(on)
  await start($)
  await slash($, URL_1)
  await w.clock.advance(1_000)
  w.pr.comments = nodes(comment(w))
  await settle(w)
  expect(w.prompts).toHaveLength(1)
})

test('the result of a followed command reaches Claude unchanged', async ($, on) => {
  const w = engine(on)
  await start($)
  w.bash = () => URL_1
  const result = await $.tool.call({ tool: 'Bash', command: 'gh pr create --fill' })
  expect(result.text).toBe(URL_1)
})

test('a read that keeps failing is given up with one notification', async ($, on) => {
  const w = await opened($, on)
  w.isOffline = true
  await event(w)
  await w.clock.advance(FOUR_HOURS_MS)
  expect(w.toasts).toEqual(["pr-watch: can't read acme/app#1: no network"])
})
