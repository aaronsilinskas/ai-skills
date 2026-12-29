/** One pull request this session watches, and what it was last told about it. */
export type Watch = {
  url: string
  /** `owner/repo#12`. */
  name: string
  /** The subagent whose `gh pr create` opened it; absent for the main session's and for one the user added. */
  openedBy?: string
  /**
   * Set for a pull request seen in the output of `gh pr create`: when that
   * command started, epoch ms. An older one was only mentioned there.
   */
  createdAfter?: number
  /** When the watch began, epoch ms: on one the user added, older comments are not news. */
  startedAt: number
  /** Comments and reviews already dealt with; null until the first read of one the user added. */
  seen: string[] | null
  /** The failed check runs already reported. */
  failing: string[]
  /** A failure was reported, and not yet that every check passed. */
  hasFailed: boolean
  /** The head commit whose conflict was reported, while it lasts. No event says that a push resolved one. */
  conflictHead: string | null
  /** Why nothing listens to it any more, null while something does. */
  error: string | null
}

/** One finished command of this session that posted to GitHub. */
export type Post = {
  startedAt: number
  endedAt: number
  /** The ids its output held, by which its comments are told from the user's. */
  ids: string[]
  /**
   * One entry for each `gh pr review`, which prints no id: the end of the
   * pull request's name as the command gave it (`#12`), '' for the branch's own.
   */
  reviews: string[]
}

declare module 'claude-code' {
  interface PluginState {
    'pr-watch': {
      watches: Shaped<Watch[]>
      posts: Shaped<Post[]>
      /** News the session has not taken yet. */
      outbox: string[]
    }
  }
}
