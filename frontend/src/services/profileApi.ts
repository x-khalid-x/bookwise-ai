/**
 * Profile operations: server-stored by default, browser-stored when the
 * frontend is built for the public cloud demo (VITE_PROFILE_STORAGE=browser).
 */

import * as server from './api'
import * as local from './localProfileApi'

const impl = () =>
  import.meta.env.VITE_PROFILE_STORAGE === 'browser' ? local : server

export const createProfile: typeof server.createProfile = (...args) =>
  impl().createProfile(...args)

export const getProfile: typeof server.getProfile = (...args) =>
  impl().getProfile(...args)

export const updateProfile: typeof server.updateProfile = (...args) =>
  impl().updateProfile(...args)

export const putPreferences: typeof server.putPreferences = (...args) =>
  impl().putPreferences(...args)

export const deleteProfile: typeof server.deleteProfile = (...args) =>
  impl().deleteProfile(...args)

export const getLibrary: typeof server.getLibrary = (...args) =>
  impl().getLibrary(...args)

export const addFavorite: typeof server.addFavorite = (...args) =>
  impl().addFavorite(...args)

export const removeFavorite: typeof server.removeFavorite = (...args) =>
  impl().removeFavorite(...args)

export const setRating: typeof server.setRating = (...args) =>
  impl().setRating(...args)

export const removeRating: typeof server.removeRating = (...args) =>
  impl().removeRating(...args)

export const setShelf: typeof server.setShelf = (...args) =>
  impl().setShelf(...args)

export const removeShelf: typeof server.removeShelf = (...args) =>
  impl().removeShelf(...args)

export const getProfileRecommendations: typeof server.getProfileRecommendations = (
  ...args
) => impl().getProfileRecommendations(...args)

/** True when profiles are kept in the browser (no server account). */
export const browserProfiles = () =>
  import.meta.env.VITE_PROFILE_STORAGE === 'browser'
