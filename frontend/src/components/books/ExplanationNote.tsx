import type { Explanation } from '../../types/api'

/** Shows the reason a book is suggested, in plain language. */
export default function ExplanationNote({
  explanation,
}: {
  explanation?: Explanation | null
}) {
  if (!explanation) return null

  return (
    <p className="explanation-note">
      <span className="explanation-spark" aria-hidden="true">
        ✦
      </span>
      {explanation.text}
    </p>
  )
}
