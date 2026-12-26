import happy from './assets/murugan-happy.webp'
import angry from './assets/murugan-angry.webp'

// Load both faces up front, so the angry one never pops in late.
new Image().src = happy
new Image().src = angry

// The purple panel with Murugan standing in it. It turns dark when he is angry.
export default function Stage({ mood = 'happy', className = '', children }) {
  return (
    <div className={`stage ${mood} ${className}`}>
      {children}
      <img
        className="murugan"
        src={mood === 'angry' ? angry : happy}
        alt={mood === 'angry' ? 'Murugan, annoyed' : 'Murugan, smiling'}
      />
    </div>
  )
}
