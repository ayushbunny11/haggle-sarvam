import Stage from '../Stage.jsx'

export default function Welcome({ onPlay }) {
  return (
    <>
      <Stage className="welcome">
        <img className="logo" src="/logo.svg" alt="" width="72" height="72" />
        <h1>haggle</h1>
        <p>Learn Tamil.<br /><b>Win the price.</b></p>
      </Stage>
      <div className="body">
        <button className="primary" onClick={onPlay}>Play</button>
        <p className="note">Speak into your mic to bargain</p>
      </div>
    </>
  )
}
