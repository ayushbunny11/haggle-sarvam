import { useState } from 'react'
import PickItem from './screens/PickItem.jsx'
import Haggle from './screens/Haggle.jsx'
import Result from './screens/Result.jsx'

const screens = { pick: PickItem, haggle: Haggle, result: Result }

export default function App() {
  const [screen, setScreen] = useState('pick')
  const Screen = screens[screen]

  return (
    <main>
      <h1>Haggle</h1>
      <Screen goTo={setScreen} />
    </main>
  )
}
