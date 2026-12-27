import type { MessageSchema } from '../ru'
import auth from './auth'
import club from './club'
import common from './common'
import game from './game'
import nav from './nav'
import stats from './stats'
import tournament from './tournament'

export default { common, nav, auth, game, tournament, stats, club } satisfies MessageSchema
