import type { Post } from '../types'

/** GitHub's clock and this machine's differ a little, and its times are whole seconds. */
export const CLOCK_SLACK_MS = 5_000

/** What one `gh` call in a shell command does, as far as this plugin cares. */
type GhCall = 'create' | 'comment' | 'review' | 'list' | 'other'

function kindOf(call: string): GhCall {
  if (/^pr\s+create\b/.test(call)) return 'create'
  if (/^(pr|issue)\s+comment\b/.test(call)) return 'comment'
  if (/^pr\s+review\b/.test(call)) return 'review'
  if (/^(pr|issue)\s+view\b/.test(call)) return 'list'
  if (!/^api\b/.test(call)) return 'other'
  if (/^api\s+graphql\b/.test(call)) return /\bmutation\b/.test(call) ? 'comment' : 'list'
  const method = /(?:\s-X\s*|\s--method[\s=]+)["']?([A-Za-z]+)/.exec(call)?.[1]
  const isWrite = method ? method.toUpperCase() !== 'GET' : /\s(?:-[fF]|--(?:raw-)?field|--input)/.test(call)
  return isWrite ? 'comment' : 'list'
}

function ghCalls(command: string): GhCall[] {
  const calls = command.split(/\bgh\s+/).slice(1)
  return calls.map(call => kindOf(call.replace(/^(?:(?:-R|--repo)[\s=]+\S+\s+)+/, '')))
}

/** What a shell command does on GitHub that this plugin follows. */
export type GhUse = { creates: boolean; posts: boolean }

export function ghUse(command: string): GhUse {
  const calls = ghCalls(command)
  return { creates: calls.includes('create'), posts: calls.includes('comment') || calls.includes('review') }
}

/** The pull requests `gh pr create` printed: each URL alone on its line. */
export function createdUrls(output: string): string[] {
  const lines = output.matchAll(/^\s*(https:\/\/github\.com\/[\w.-]+\/[\w.-]+\/pull\/\d+)\s*$/gm)
  return [...new Set([...lines].map(m => m[1] ?? ''))]
}

/**
 * What a finished command posted. Its output's ids count only when no call in
 * it could have listed somebody else's comments.
 */
export function postOf(command: string, output: string, startedAt: number, endedAt: number): Post {
  const calls = ghCalls(command)
  const ids = calls.includes('list') ? [] : (output.match(/\b(?:\d{7,}|(?:IC|PRR|PRRC)_[\w-]+)/g) ?? [])
  return { startedAt, endedAt, ids: [...new Set(ids)], reviews: calls.filter(c => c === 'review').length }
}

/** Whether something of time *at* could come from the command. */
export function isWithin(post: Post, at: number): boolean {
  return at >= post.startedAt - CLOCK_SLACK_MS && at <= post.endedAt + CLOCK_SLACK_MS
}
