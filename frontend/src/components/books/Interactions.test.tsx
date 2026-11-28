import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { profileValue } from '../../test/profileValue'
import Wrapper from '../../test/Wrapper'
import ExplanationNote from './ExplanationNote'
import FavoriteButton from './FavoriteButton'
import StarRating from './StarRating'
import StatusSelect from './StatusSelect'

describe('FavoriteButton', () => {
  it('adds a book to the favorites', async () => {
    const toggleFavorite = vi.fn().mockResolvedValue(undefined)
    render(
      <Wrapper value={profileValue({ toggleFavorite })}>
        <FavoriteButton isbn="123" title="Dune" />
      </Wrapper>,
    )

    const button = screen.getByRole('button', { name: /Ajouter aux favoris/ })
    expect(button).toHaveAttribute('aria-pressed', 'false')

    await userEvent.click(button)
    expect(toggleFavorite).toHaveBeenCalledWith('123')
  })

  it('reflects an existing favorite', () => {
    render(
      <Wrapper value={profileValue({ favorites: new Set(['123']) })}>
        <FavoriteButton isbn="123" title="Dune" />
      </Wrapper>,
    )

    expect(
      screen.getByRole('button', { name: /Dans mes favoris/ }),
    ).toHaveAttribute('aria-pressed', 'true')
  })

  it('stays usable when the request fails', async () => {
    const toggleFavorite = vi.fn().mockRejectedValue(new Error('down'))
    render(
      <Wrapper value={profileValue({ toggleFavorite })}>
        <FavoriteButton isbn="123" title="Dune" />
      </Wrapper>,
    )

    const button = screen.getByRole('button')
    await userEvent.click(button)
    expect(button).toBeEnabled()
  })
})

describe('StarRating', () => {
  it('rates, and clears when the same star is clicked again', async () => {
    const rate = vi.fn().mockResolvedValue(undefined)
    const { rerender } = render(
      <Wrapper value={profileValue({ rate })}>
        <StarRating isbn="123" title="Dune" />
      </Wrapper>,
    )

    expect(screen.getByText('Pas encore noté')).toBeVisible()
    await userEvent.click(screen.getByRole('button', { name: '4 sur 5' }))
    expect(rate).toHaveBeenLastCalledWith('123', 4)

    rerender(
      <Wrapper value={profileValue({ rate, ratings: { '123': 4 } })}>
        <StarRating isbn="123" title="Dune" />
      </Wrapper>,
    )
    expect(screen.getByText('4/5')).toBeVisible()
    await userEvent.click(screen.getByRole('button', { name: '4 sur 5' }))
    expect(rate).toHaveBeenLastCalledWith('123', null)
  })
})

describe('ExplanationNote', () => {
  it('renders nothing without explanation', () => {
    const { container } = render(<ExplanationNote explanation={null} />)
    expect(container).toBeEmptyDOMElement()
  })

  it('shows only the plain-language reason', () => {
    render(
      <ExplanationNote
        explanation={{
          kind: 'm3_fusion',
          exact: true,
          method: 'M3-RRF',
          text: 'Retenu par M1 et M2.',
          details: {},
        }}
      />,
    )

    expect(screen.getByText(/Retenu par M1 et M2/)).toBeVisible()
    // Technical labels (engine names) are never rendered.
    expect(screen.queryByText('Moteur M3')).not.toBeInTheDocument()
  })
})

describe('StatusSelect', () => {
  it('changes the reading status and can clear it', async () => {
    const setStatus = vi.fn().mockResolvedValue(undefined)
    render(
      <Wrapper value={profileValue({ setStatus, statuses: { '1': 'reading' } })}>
        <StatusSelect isbn="1" title="Dune" />
      </Wrapper>,
    )

    const select = screen.getByLabelText(/Statut de lecture de Dune/)
    expect(select).toHaveValue('reading')

    await userEvent.selectOptions(select, 'finished')
    expect(setStatus).toHaveBeenLastCalledWith('1', 'finished')

    await userEvent.selectOptions(select, '')
    expect(setStatus).toHaveBeenLastCalledWith('1', null)
  })
})
