import type { Post } from '../types'

const PULL_REQUEST_URL = /https:\/\/github\.com\/[\w.-]+\/[\w.-]+\/pull\/\d+/gi

/** The pull requests a text links to, spelled one way however they were typed. */
export function pullRequestUrls(text: string): string[] {
  return [...new Set((text.match(PULL_REQUEST_URL) ?? []).map(url => url.toLowerCase()))]
}

/** `owner/repo#12`. */
export function nameOf(url: string): string {
  return url.replace('https://github.com/', '').replace('/pull/', '#')
}

const HEREDOC = /<<-?\s*(['"]?)(\w+)\1([^\n]*)\n[\s\S]*?\n[ \t]*\2(?=\s|\)|$)/g
const SHELL_PIECE = /'([^']*)'|"((?:\\[\s\S]|[^"\\])*)"|\\([\s\S])|(\$\(|[;&|()\n`])|(\s+)|([^\s'"\\;&|()`$]+|\$)/g

/** The simple commands of a shell line, each as its words, so that quoted text is never taken for a command. */
function simpleCommands(line: string): string[][] {
  const commands: string[][] = [[]]
  let word: string | null = null
  const endWord = () => {
    if (word !== null) commands.at(-1)?.push(word)
    word = null
  }
  for (const [, single, double, escaped, separator, space, plain] of line.replace(HEREDOC, '$3\n').matchAll(SHELL_PIECE)) {
    if (escaped === '\n') continue
    if (separator !== undefined || space !== undefined) endWord()
    else word = (word ?? '') + (single ?? double ?? escaped ?? plain ?? '')
    if (separator !== undefined) commands.push([])
  }
  endWord()
  return commands
}

/** Words that may stand before the command's name. */
const PREFIX = /^(\w+=.*|if|then|else|do|while|time|env|command|!|\{)$/s

/** `read` is a call whose output can hold other people's comments. */
type GhCall = { kind: 'create' | 'post' | 'review' | 'read' | 'other'; /** For a review, the end of the pull request's name, as far as the call gives it. */ target: string }

function apiKind(args: string[]): GhCall['kind'] {
  if (args.includes('graphql')) return args.some(a => /\bmutation\b/.test(a)) ? 'post' : 'read'
  const at = args.findIndex(a => /^(-X|--method)/.test(a))
  const method = at < 0 ? '' : args[at]?.replace(/^(-X|--method)=?/, '') || args[at + 1] || ''
  const isWrite = method ? method.toUpperCase() !== 'GET' : args.some(a => /^(-[fF]|--(raw-)?field|--input)/.test(a))
  return isWrite ? 'post' : 'read'
}

function ghCallOf(words: string[]): GhCall | undefined {
  const start = words.findIndex(w => !PREFIX.test(w))
  if (words[start] !== 'gh') return undefined
  const args: string[] = []
  let repo = ''
  for (let i = start + 1; i < words.length; i++) {
    const word = words[i] ?? ''
    if (word === '-R' || word === '--repo') repo = words[++i] ?? ''
    else if (word.startsWith('--repo=')) repo = word.slice('--repo='.length)
    else args.push(word)
  }
  const [noun = '', verb = '', subject = ''] = args
  if (noun === 'api') return { kind: apiKind(args), target: '' }
  if (noun === 'search') return { kind: 'read', target: '' }
  if (noun !== 'pr' && noun !== 'issue') return { kind: 'other', target: '' }
  if (verb === 'comment') return { kind: 'post', target: '' }
  if (verb === 'view' || verb === 'list' || verb === 'status') return { kind: 'read', target: '' }
  if (noun === 'pr' && verb === 'create') return { kind: 'create', target: '' }
  if (noun === 'pr' && verb === 'review') {
    const [url] = pullRequestUrls(subject)
    return { kind: 'review', target: url ? nameOf(url) : /^\d+$/.test(subject) ? `${repo.toLowerCase()}#${subject}` : '' }
  }
  return { kind: 'other', target: '' }
}

/** What a shell command does on GitHub that this plugin follows. */
export type GhUse = {
  creates: boolean
  posts: boolean
  /** Its output can hold comments it did not post. */
  reads: boolean
  reviews: string[]
}

export function ghUse(command: string): GhUse {
  const calls = simpleCommands(command).flatMap(words => ghCallOf(words) ?? [])
  const has = (kind: GhCall['kind']) => calls.some(c => c.kind === kind)
  return {
    creates: has('create'),
    posts: has('post') || has('review'),
    reads: has('read'),
    reviews: calls.filter(c => c.kind === 'review').map(c => c.target),
  }
}

/** What a finished command posted, by the ids in its output. */
export function postOf(use: GhUse, output: string, startedAt: number, endedAt: number): Post {
  const ids = use.reads ? [] : (output.match(/(?<!\d)\d{7,}|\b(?:IC|PRR|PRRC)_[\w-]+/g) ?? [])
  return { startedAt, endedAt, ids: [...new Set(ids)], reviews: use.reviews }
}

/** GitHub's clock and this machine's differ a little, and its times are whole seconds. */
const CLOCK_SLACK_MS = 5_000

export function couldComeFrom(post: Post, at: number): boolean {
  return at >= post.startedAt - CLOCK_SLACK_MS && at <= post.endedAt + CLOCK_SLACK_MS
}
