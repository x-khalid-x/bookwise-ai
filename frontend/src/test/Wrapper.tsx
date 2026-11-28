import type { ReactNode } from 'react'
import { MemoryRouter } from 'react-router-dom'
import { ProfileContext } from '../context/profileContext'
import type { ProfileContextValue } from '../context/profileContext'

export default function Wrapper({
  value,
  children,
}: {
  value: ProfileContextValue
  children: ReactNode
}) {
  return (
    <MemoryRouter>
      <ProfileContext.Provider value={value}>
        {children}
      </ProfileContext.Provider>
    </MemoryRouter>
  )
}