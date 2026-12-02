import React from 'react';
import { createRoot } from 'react-dom/client';
import { api, ApiError, apiUrl } from './api';
import './styles.css';
import './interactive.css';
import ForumThreadCard from './ForumThreadCard.jsx';

const nav = [
  ['inicio', 'Inicio', 'spark'],
  ['recursos', 'Recursos', 'book'],
  ['autodiagnostico', 'Mi bienestar', 'heart'],
  ['agenda', 'Orientación', 'calendar'],
  ['comunidad', 'Comunidad', 'chat'],
];
const pages = ['inicio', 'recursos', 'autodiagnostico', 'agenda', 'comunidad', 'panel', 'login'];
const names = Object.fromEntries(nav.map(([id, label]) => [id, label]));
names.panel = 'Administración';
names.login = 'Acceso PIBE';

function getPage() {
  const hash = window.location.hash.replace(/^#\/?/, '').split('?')[0];
  return pages.includes(hash) ? hash : 'inicio';
}
function navigate(id) {
  if (getPage() === id) {
    document.documentElement.scrollTop = 0;
    document.body.scrollTop = 0;
  } else window.location.hash = `#${id}`;
}

function Icon({ name, size = 20, strokeWidth = 1.7 }) {
  const p = {
    arrow:<><path d="M4 12h15"/><path d="m13 5 7 7-7 7"/></>,
    book:<><path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v16H6.5A2.5 2.5 0 0 0 4 21.5z"/><path d="M4 5.5v16M8 7h8M8 11h7"/></>,
    heart:<><path d="M20.8 8.7c0 5.1-8.8 10.3-8.8 10.3S3.2 13.8 3.2 8.7A4.7 4.7 0 0 1 12 6.1a4.7 4.7 0 0 1 8.8 2.6Z"/><path d="M8.5 10.8h2l1-2.2 1.8 4.2 1-2h1.7"/></>,
    calendar:<><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M16 3v4M8 3v4M3 10h18M8 14h2m3 0h2m-7 3h2"/></>,
    chat:<><path d="M20 11.5a7.5 7.5 0 0 1-7.5 7.5H5l-2 2v-9.5A7.5 7.5 0 0 1 10.5 4h2A7.5 7.5 0 0 1 20 11.5Z"/><path d="M8 11h8M8 14.5h5"/></>,
    pin:<><path d="M20 10c0 5-8 11-8 11S4 15 4 10a8 8 0 1 1 16 0Z"/><circle cx="12" cy="10" r="2.5"/></>,
    leaf:<><path d="M20 4c-8 0-14 3-14 10a6 6 0 0 0 6 6c7 0 8-8 8-16Z"/><path d="M4 21c2-6 6-9 12-12"/></>,
    clock:<><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></>,
    lock:<><rect x="4" y="10" width="16" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3m-4 5v2"/></>,
    spark:<><path d="m12 3 1.7 5.3L19 10l-5.3 1.7L12 17l-1.7-5.3L5 10l5.3-1.7L12 3Z"/><path d="m19 15 .8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8L19 15Z"/></>,
    logout:<><path d="M10 17l5-5-5-5M15 12H3"/><path d="M12 3h6a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-6"/></>,
    shield:<><path d="M12 22s8-4 8-11V5l-8-3-8 3v6c0 7 8 11 8 11Z"/><path d="m9 12 2 2 4-4"/></>,
    download:<><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5M12 15V3"/></>,
    close:<><path d="m18 6-12 12M6 6l12 12"/></>,
    check:<><path d="m5 12 4 4L19 6"/></>,
    search:<><circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/></>,
    more:<><circle cx="5" cy="12" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/></>,
  };
  return <svg aria-hidden="true" width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round">{p[name] || p.spark}</svg>;
}

function Brand() {
  return <button className="brand interactive-brand" onClick={() => navigate('inicio')} aria-label="PIBE, ir al inicio">
    <span className="brand-mark" aria-hidden="true"><svg viewBox="0 0 40 40"><path d="M20 4c8.8 0 16 7.2 16 16S28.8 36 20 36 4 28.8 4 20 11.2 4 20 4Z"/><path d="M11 23c4.2-1.2 6.7-4.1 7.5-8.7 4.7 1.1 8.2 4.2 10.5 9.1-4.2 1.2-6.7 4.1-7.5 8.7-4.7-1.1-8.2-4.2-10.5-9.1Z"/><circle cx="20" cy="20" r="2.2"/></svg></span>
    <span className="brand-type"><strong>PIBE</strong><small>Bienestar estudiantil</small></span>
  </button>;
}

function DemoNotice({ apiReady }) {
  const apiLabel = apiReady === null ? 'Conectando servicios…' : apiReady ? 'API conectada' : 'API desconectada';
  return <div className="demo-notice"><span className="demo-dot"/>Demo académica · usa datos ficticios <span className="notice-divider"/>No ingreses información sensible <span className={`api-status ${apiReady ? 'online' : ''}`}><i/>{apiLabel}</span></div>;
}

function Header({ page, user, apiReady, onLogout }) {
  const visibleNav = user ? [...nav] : nav.filter(([id]) => ['inicio','recursos','autodiagnostico','agenda','comunidad'].includes(id));
  if (user && ['orientador','admin_dae'].includes(user.role)) visibleNav.push(['panel','Panel DAE','shield']);
  return <header className="site-header"><div className="header-inner">
    <Brand/>
    <nav className="main-nav" aria-label="Navegación principal">{visibleNav.map(([id,label,icon])=><button key={id} className={`nav-link ${page===id?'active':''}`} onClick={()=>navigate(id)} aria-current={page===id?'page':undefined}>{label}</button>)}</nav>
    <div className="header-actions">{user ? <><span className="header-user"><span className="header-avatar">{(user.alias||'P').slice(0,1)}</span><span><strong>{user.alias}</strong><small>{user.role_label}</small></span></span><button className="icon-button" onClick={onLogout} aria-label="Cerrar sesión" title="Cerrar sesión"><Icon name="logout" size={18}/></button></> : <><span className="access-label"><Icon name="lock" size={14}/> Acceso propio de PIBE</span><button className="header-cta" onClick={()=>navigate('login')}>Iniciar sesión <Icon name="arrow" size={16}/></button></>}</div>
    <details className="mobile-nav"><summary aria-label="Abrir menú"><span/><span/></summary><nav aria-label="Navegación móvil">{visibleNav.map(([id,label])=><button key={id} onClick={(event)=>{event.currentTarget.closest('details').open=false;navigate(id)}} aria-current={page===id?'page':undefined}>{label}</button>)}{!user&&<button onClick={(event)=>{event.currentTarget.closest('details').open=false;navigate('login')}}>Iniciar sesión</button>}</nav></details>
  </div></header>;
}

function PageHeader({ title, description, status, action }) {
  return <div className="page-heading"><div><h1>{title}</h1><p>{description}</p></div><div className="page-heading-side">{status&&<span className="page-note"><span className="note-dot"/>{status}</span>}{action}</div></div>;
}

function Alert({ tone='info', children, action }) {
  return <div className={`app-alert ${tone}`} role={tone==='error'?'alert':'status'}><span className="alert-icon"><Icon name={tone==='success'?'check':tone==='error'?'close':tone==='warning'?'lock':'spark'} size={18}/></span><div className="alert-copy">{children}</div>{action}</div>;
}

function HeroPhoto() {
  return <figure className="hero-photo">
    <img src="/images/pibe-acompanamiento.webp" alt="Dos estudiantes conversan con calma en un espacio común del campus." fetchPriority="high"/>
    <figcaption><span>Bienestar estudiantil</span><span>Un espacio para conversar y encontrar apoyo.</span></figcaption>
  </figure>;
}

const services = [
  { icon:'heart', title:'Orientación psicoacadémica', description:'Conoce las opciones de acompañamiento y decide si quieres solicitar orientación.', tag:'Acompañamiento', target:'agenda' },
  { icon:'book', title:'Organización y estudio', description:'Revisa ideas y recursos para ordenar evaluaciones, tareas y trabajos grupales.', tag:'Vida académica', target:'recursos' },
  { icon:'leaf', title:'Espacios para pausar', description:'Encuentra información sobre espacios de estudio, descanso y bienestar.', tag:'Espacios', target:'recursos' },
];

function Home({ user, apiReady }) {
  if (user) return <Dashboard user={user} apiReady={apiReady}/>;
  return <main>
    <section className="home-hero content-width"><div className="hero-copy"><h1>Tu bienestar también es parte de tu vida <em>estudiantil.</em></h1><p className="hero-lede">Una plataforma para acercarte a recursos de apoyo, herramientas de reflexión y orientación estudiantil.</p><div className="hero-actions"><button className="button button-primary" onClick={()=>navigate('recursos')}>Explorar recursos <Icon name="arrow" size={17}/></button><button className="text-link" onClick={()=>navigate('login')}>Entrar a mi espacio</button></div><div className="hero-trust"><span className="trust-icon"><Icon name="shield" size={16}/></span><span>Acceso propio · Privacidad desde el diseño · Orientación voluntaria</span></div></div><HeroPhoto/></section>
    <section className="quick-section content-width"><div className="section-intro"><div><h2>¿Qué necesitas hoy?</h2><p>Elige por dónde quieres comenzar.</p></div><button className="underlined-link" onClick={()=>navigate('recursos')}>Ver todos los recursos <Icon name="arrow" size={16}/></button></div><div className="quick-links"><QuickLink icon="book" title="Encontrar apoyo" detail="Servicios y herramientas" target="recursos" tone="green"/><QuickLink icon="heart" title="Hacer una pausa" detail="Guía de bienestar" target="autodiagnostico" tone="yellow"/><QuickLink icon="calendar" title="Conversar con alguien" detail="Orientación estudiantil" target="agenda" tone="blue"/><QuickLink icon="chat" title="Sentirte acompañado" detail="Comunidad estudiantil" target="comunidad" tone="pink"/></div></section>
    <section className="home-resources content-width"><div className="home-resource-intro"><h2>Encuentra una ruta de apoyo que se ajuste a tu momento.</h2><p>PIBE reúne categorías de apoyo psicoacadémico, organización y espacios para que puedas conocer las alternativas disponibles.</p><button className="button button-outline" onClick={()=>navigate('recursos')}>Explorar el directorio <Icon name="arrow" size={16}/></button></div><div className="service-list compact">{services.map((item,index)=><button className="service-row service-button" key={item.title} onClick={()=>navigate(item.target)}><span className={`service-icon service-icon-${index}`}><Icon name={item.icon}/></span><span className="service-main"><span className="service-tag">{item.tag}</span><strong>{item.title}</strong><span>{item.description}</span></span><Icon name="arrow" size={17}/></button>)}</div></section>
    <section className="self-check-band content-width"><div className="self-check-mark"><Icon name="spark" size={24}/></div><div><h2>Una herramienta para hacer una pausa</h2><p>El autodiagnóstico sería orientativo. Su instrumento y sus mensajes requieren validación profesional antes de habilitarse.</p></div><button className="button button-light" onClick={()=>navigate('autodiagnostico')}>Ver la propuesta <Icon name="arrow" size={16}/></button></section>
    <section className="content-width"><SupportStrip/></section>
  </main>;
}

function QuickLink({icon,title,detail,target,tone}){return <button className="quick-link" onClick={()=>navigate(target)}><span className={`quick-icon qi-${tone}`}><Icon name={icon} size={21}/></span><span><strong>{title}</strong><small>{detail}</small></span><Icon name="arrow" size={16}/></button>}

function Dashboard({ user, apiReady }) {
  const [reservations,setReservations]=React.useState([]);const [slots,setSlots]=React.useState([]);const [history,setHistory]=React.useState([]);const [loading,setLoading]=React.useState(true);
  React.useEffect(()=>{let alive=true;Promise.all([api('/reservations/').catch(()=>[]),api('/slots/').catch(()=>[]),api('/mood/history/').catch(()=>[])]).then(([r,s,h])=>{if(alive){setReservations(Array.isArray(r)?r:[]);setSlots(Array.isArray(s)?s:[]);setHistory(Array.isArray(h)?h:[]);setLoading(false)}});return()=>{alive=false}},[]);
  const next=reservations.filter(r=>['pending','confirmed'].includes(r.state)).sort((a,b)=>new Date(a.slot.starts_at)-new Date(b.slot.starts_at))[0];
  return <main className="dashboard-shell content-width"><div className="dashboard-welcome"><div><span className="welcome-date">{new Intl.DateTimeFormat('es-CL',{weekday:'long',day:'numeric',month:'long'}).format(new Date())}</span><h1>Hola, <em>{user.alias}</em></h1><p>Tu espacio para encontrar apoyo y acompañar tu vida estudiantil, a tu propio ritmo.</p></div><span className="secure-session"><Icon name="lock" size={15}/> Sesión privada</span></div>
    <div className="dashboard-grid"><section className="dashboard-primary"><div className="dashboard-section-title"><div><h2>¿Por dónde quieres empezar?</h2><p>Elige el apoyo que mejor se ajuste a este momento.</p></div></div><div className="dashboard-modules"><ModuleCard icon="heart" tone="green" title="Mi bienestar" detail="Revisa la herramienta orientativa y su estado de validación." action="Abrir espacio" onClick={()=>navigate('autodiagnostico')}/><ModuleCard icon="calendar" tone="yellow" title="Orientación" detail={next?`Próxima hora: ${formatDate(next.slot.starts_at)}`:'Consulta los horarios disponibles y solicita una hora.'} action={next?'Ver mis horas':'Buscar un horario'} onClick={()=>navigate('agenda')}/><ModuleCard icon="chat" tone="blue" title="Comunidad" detail="Comparte una idea o encuentra conversaciones de apoyo." action="Entrar al foro" onClick={()=>navigate('comunidad')}/></div>
      <section className="dashboard-feature"><div className="feature-top"><div><span className="feature-kicker">UN PUNTO DE PARTIDA</span><h2>El apoyo se construye a tu ritmo.</h2></div><span className="feature-orbit"><Icon name="spark" size={24}/></span></div><p>Puedes revisar información, conocer tus alternativas o solicitar orientación cuando tú lo decidas.</p><button className="text-link" onClick={()=>navigate('recursos')}>Explorar el directorio <Icon name="arrow" size={15}/></button><div className="feature-path"><span><i/>Recursos</span><b/><span><i/>Orientación</span><b/><span><i/>Comunidad</span></div></section>
    </section><aside className="dashboard-aside"><section className="aside-card next-card"><div className="aside-title"><span><Icon name="calendar" size={18}/></span><strong>Tu agenda</strong><button onClick={()=>navigate('agenda')}>Ver todo</button></div>{loading?<div className="loading-line"/>:next?<div className="next-appointment"><span className="appointment-day">{new Intl.DateTimeFormat('es-CL',{day:'2-digit',month:'short'}).format(new Date(next.slot.starts_at))}</span><div><strong>{next.slot.service_label}</strong><small>{formatDate(next.slot.starts_at)}</small></div><span className="state-pill">Confirmada</span></div>:<div className="empty-mini"><p>Aún no tienes una hora agendada.</p><button className="text-link" onClick={()=>navigate('agenda')}>Buscar horarios <Icon name="arrow" size={14}/></button></div>}</section>
      <section className="aside-card overview-card"><div className="aside-title"><span><Icon name="spark" size={18}/></span><strong>Tu actividad</strong></div><div className="overview-stat"><span>Horas disponibles</span><strong>{slots.length}</strong></div><div className="overview-stat"><span>Reflexiones guardadas</span><strong>{history.length}</strong></div><div className="overview-foot"><Icon name="lock" size={14}/> Solo tú puedes ver tu historial.</div></section>
      <section className="privacy-card"><span><Icon name="shield" size={18}/></span><div><strong>Tu privacidad es importante</strong><p>El foro muestra tu alias. La cuenta y el perfil anónimo se administran con acceso restringido.</p></div></section>
    </aside></div>{!apiReady&&<Alert tone="warning">La API no está conectada. Inicia el backend local para acceder a tu agenda, cuenta e historial.</Alert>}<SupportStrip/></main>;
}

function ModuleCard({icon,tone,title,detail,action,onClick}){return <article className="module-card"><span className={`module-icon ${tone}`}><Icon name={icon} size={21}/></span><h3>{title}</h3><p>{detail}</p><button className="module-action" onClick={onClick}>{action}<Icon name="arrow" size={15}/></button></article>}

function LoginPage({ onLogin, notice }) {
  const [mode,setMode]=React.useState('login');const [firstName,setFirstName]=React.useState('');const [lastName,setLastName]=React.useState('');const [email,setEmail]=React.useState('');const [password,setPassword]=React.useState('');const [busy,setBusy]=React.useState(false);const [error,setError]=React.useState('');const [message,setMessage]=React.useState(notice||'');
  const submit=async(event)=>{event.preventDefault();setError('');setMessage('');setBusy(true);try{if(mode==='register'){const result=await api('/auth/register/',{method:'POST',body:{first_name:firstName.trim(),last_name:lastName.trim(),email,password}});setMessage(result.detail);setMode('login')}else{const result=await api('/auth/login/',{method:'POST',body:{email,password}});onLogin(result.user)}}catch(err){setError(err.message||'No se pudo completar la solicitud.')}finally{setBusy(false)}};
  const resend=async()=>{setError('');setMessage('');try{const result=await api('/auth/resend-verification/',{method:'POST',body:{email}});setMessage(result.detail)}catch(e){setError(e.message)}};
  return <main className="auth-page"><div className="auth-layout content-width"><section className="auth-story"><div className="auth-story-mark"><Icon name="heart" size={25}/></div><h1>Un espacio pensado para acompañarte.</h1><p>Accede a los recursos de bienestar, orientación y comunidad que propone PIBE.</p><div className="auth-promises"><span><Icon name="shield" size={17}/> Cuenta propia de PIBE</span><span><Icon name="lock" size={17}/> No es el inicio de sesión institucional</span><span><Icon name="leaf" size={17}/> Tú decides cuándo pedir apoyo</span></div><div className="auth-quote"><span>“</span><p>Un primer paso puede ser simplemente encontrar la información que necesitas.</p></div></section><section className="auth-panel"><div className="auth-panel-head"><span className="auth-kicker">{mode==='login'?'BIENVENIDA/O':'CREAR UNA CUENTA'}</span><h2>{mode==='login'?'Inicia sesión':'Únete a PIBE'}</h2><p>{mode==='login'?'Usa tu correo institucional verificado.':'Regístrate con tu nombre y correo institucional para acceder.'}</p></div>{notice&&<Alert tone={notice.includes('confirmada')?'success':'warning'}>{notice}</Alert>}{message&&<Alert tone="success">{message}</Alert>}{error&&<Alert tone="error">{error}</Alert>}
      <form className="auth-form" onSubmit={submit}>{mode==='register'&&<div className="auth-name-fields"><label>Nombre<input value={firstName} onChange={e=>setFirstName(e.target.value)} autoComplete="given-name" required maxLength={150}/></label><label>Apellidos<input value={lastName} onChange={e=>setLastName(e.target.value)} autoComplete="family-name" required maxLength={150}/></label></div>}<label>Correo institucional<input type="email" autoComplete="email" value={email} onChange={e=>setEmail(e.target.value)} placeholder="nombre@institucion.cl" required maxLength={254}/></label><label>Contraseña<input type="password" autoComplete={mode==='login'?'current-password':'new-password'} value={password} onChange={e=>setPassword(e.target.value)} placeholder={mode==='login'?'Ingresa tu contraseña':'Mínimo 12 caracteres'} required minLength={mode==='register'?12:1} maxLength={128}/>{mode==='register'&&<small>Usa al menos 12 caracteres. No reutilices la contraseña de otro servicio.</small>}</label><button className="button button-primary auth-submit" disabled={busy}>{busy?'Un momento…':mode==='login'?'Iniciar sesión':'Crear cuenta'} <Icon name="arrow" size={16}/></button></form>
      {mode==='login'&&<button className="subtle-action" onClick={resend} disabled={!email}>Reenviar enlace de verificación</button>}
      <div className="auth-switch">{mode==='login'?<>¿Aún no tienes cuenta? <button onClick={()=>{setMode('register');setError('');setMessage('')}}>Crear cuenta</button></>:<>¿Ya tienes una cuenta? <button onClick={()=>{setMode('login');setError('');setMessage('')}}>Inicia sesión</button></>}</div><p className="auth-terms">En el foro participarás con tu alias. Tu nombre y correo se usan para tu cuenta y para coordinar las citas que solicites.</p></section></div><p className="auth-footnote content-width">La creación de cuenta y el correo de verificación deben configurarse para el dominio institucional autorizado antes de habilitar un piloto.</p></main>;
}

function Resources() {
  const [filter,setFilter]=React.useState('Todas');
  const rows=[
    {category:'Bienestar',title:'Programa de Bienestar Estudiantil',description:'Revisa contenidos de salud mental y autocuidado, vida saludable, prevención del consumo, actividades, convenios y canales de apoyo.',icon:'heart',href:'https://portal.inacap.cl/estudiantes/programa-de-bienestar-estudiantil'},
    {category:'Apoyo académico',title:'Biblioteca y recursos de aprendizaje',description:'Consulta libros, ebooks, bases de datos, revistas y apoyos para investigar, citar fuentes y organizar tus trabajos.',icon:'book',href:'https://portal.inacap.cl/es/biblioteca'},
    {category:'Tutorías',title:'Tutorías y apoyo al aprendizaje',description:'Conoce las tutorías de integración a la educación superior y las derivaciones a ayudantías y talleres de apoyo académico de cada sede.',icon:'chat',href:'https://portal.inacap.cl/sistema-de-admision'},
    {category:'Financiamiento',title:'Becas y beneficios estudiantiles',description:'Explora becas internas y beneficios estatales como Gratuidad, FUAS, CAE y TNE, junto con sus requisitos y pasos de postulación.',icon:'spark',href:'https://portal.inacap.cl/financiamiento-estudiantil'},
    {category:'Inclusión',title:'Diversidad, inclusión y convivencia',description:'Consulta las orientaciones institucionales y conoce a qué equipo de tu sede acudir para solicitar apoyo o una derivación.',icon:'shield',href:'https://portal.inacap.cl/diversidad-genero-inclusion-y-convivencia'},
  ];
  const filters=['Todas',...new Set(rows.map(item=>item.category))];
  const visible=rows.filter(item=>filter==='Todas'||item.category===filter);
  return <main className="page-shell content-width">
    <PageHeader title="Recursos para acompañarte" description="Encuentra rutas oficiales de INACAP para el bienestar, el estudio, la inclusión y los beneficios estudiantiles." status="Enlaces oficiales INACAP"/>
    <div className="resource-toolbar">
      <div className="filter-tabs" role="group" aria-label="Filtrar recursos">
        {filters.map(item=><button key={item} type="button" className={filter===item?'filter-tab selected':'filter-tab'} onClick={()=>setFilter(item)} aria-pressed={filter===item}>{item}</button>)}
      </div>
      <span className="result-count">{visible.length} {visible.length===1?'recurso':'recursos'}</span>
    </div>
    <div className="directory-list">
      {visible.map((item,index)=><article className="directory-item" key={item.title}>
        <span className={`directory-icon d-icon-${index}`}><Icon name={item.icon}/></span>
        <div className="directory-content">
          <span className="directory-label">{item.category}</span>
          <h2>{item.title}</h2>
          <p>{item.description}</p>
          <a className="directory-link" href={item.href} target="_blank" rel="noreferrer">Abrir recurso en INACAP <Icon name="arrow" size={15}/></a>
        </div>
      </article>)}
    </div>
    <SupportStrip/>
  </main>;
}

function Appointments({ user }) {
  const [slots, setSlots] = React.useState([]);
  const [reservations, setReservations] = React.useState([]);
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState('');
  const [notice, setNotice] = React.useState('');
  const [busyAction, setBusyAction] = React.useState('');
  const [confirmingCancel, setConfirmingCancel] = React.useState('');
  const [rescheduleId, setRescheduleId] = React.useState('');
  const [replacementSlotId, setReplacementSlotId] = React.useState('');

  const load = React.useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [availableSlots, ownReservations] = await Promise.all([
        api('/slots/'),
        api('/reservations/'),
      ]);
      setSlots(Array.isArray(availableSlots) ? availableSlots : []);
      setReservations(Array.isArray(ownReservations) ? ownReservations : []);
    } catch (err) {
      setError(err.statusCode === 0
        ? 'No se pudo conectar con la agenda. Revisa la conexión e inténtalo nuevamente.'
        : err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  React.useEffect(() => {
    if (user?.role === 'student') load();
  }, [user, load]);

  const reserve = async (slot) => {
    setBusyAction(`reserve:${slot.id}`);
    setError('');
    setNotice('');
    try {
      const result = await api('/reservations/', {
        method: 'POST',
        body: { slot_id: slot.id },
      });
      setNotice(result.notification_sent === false
        ? 'La reserva quedó confirmada; el aviso por correo no pudo enviarse.'
        : 'La reserva quedó confirmada. Puedes revisarla en Mis reservas.');
      await load();
    } catch (err) {
      if (err.statusCode === 409) await load();
      setError(err.statusCode === 409
        ? 'Ese horario acaba de ocuparse. La agenda se actualizó; elige otra opción.'
        : err.message);
    } finally {
      setBusyAction('');
    }
  };

  const cancel = async (reservation) => {
    setBusyAction(`cancel:${reservation.id}`);
    setError('');
    setNotice('');
    try {
      await api(`/reservations/${reservation.id}/action/`, {
        method: 'POST',
        body: { action: 'cancel' },
      });
      setConfirmingCancel('');
      setNotice('La reserva fue cancelada. El horario volvió a estar disponible.');
      await load();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyAction('');
    }
  };

  const reschedule = async (reservation) => {
    if (!replacementSlotId) {
      setError('Selecciona un nuevo horario para continuar.');
      return;
    }
    setBusyAction(`reschedule:${reservation.id}`);
    setError('');
    setNotice('');
    try {
      await api(`/reservations/${reservation.id}/action/`, {
        method: 'POST',
        body: { action: 'reschedule', slot_id: replacementSlotId },
      });
      setRescheduleId('');
      setReplacementSlotId('');
      setNotice('La reserva fue cambiada al nuevo horario.');
      await load();
    } catch (err) {
      if (err.statusCode === 409) await load();
      setError(err.statusCode === 409
        ? 'El nuevo horario ya no está disponible. La agenda se actualizó; selecciona otra opción.'
        : err.message);
    } finally {
      setBusyAction('');
    }
  };

  if (user?.role === 'orientador') return <OrientationPanel user={user}/>;
  if (user?.role === 'admin_dae') {
    return <main className="page-shell content-width">
      <PageHeader title="Agenda de orientación" description="La administración puede revisar reservas desde el panel DAE."/>
      <Alert tone="info">El personal de orientación publica horarios y registra asistencia desde su agenda.</Alert>
      <button className="button button-primary" onClick={() => navigate('panel')}>Abrir panel DAE <Icon name="arrow" size={16}/></button>
    </main>;
  }

  const activeReservations = reservations.filter((item) => ['pending', 'confirmed'].includes(item.state));
  const previousReservations = reservations.filter((item) => !['pending', 'confirmed'].includes(item.state));

  return <main className="page-shell content-width">
    <PageHeader
      title="Agenda de orientación"
      description="Revisa horarios y solicita voluntariamente una conversación de apoyo."
      status="La reserva no se vincula con el historial de bienestar"
    />
    {!user ? <LoginGate title="Inicia sesión para revisar la agenda" onLogin={() => navigate('login')}/> : <>
      <div className="appointment-overview">
        <section className="appointment-story">
          <h2>Un espacio para conversar y encontrar orientación.</h2>
          <p>Elige un horario disponible y confirma la reserva. La solicitud es voluntaria y no depende de completar el autodiagnóstico.</p>
          <ul>
            <li>Los horarios se actualizan al confirmar una reserva.</li>
            <li>Puedes cancelar o cambiar una hora con al menos 24 horas de anticipación.</li>
            <li>Tu orientador verá los datos necesarios para coordinar la atención.</li>
          </ul>
          <div className="booking-identity">
            <span><Icon name="lock" size={16}/></span>
            <div>
              <strong>Reserva asociada a tu cuenta</strong>
              <p>{user.full_name || user.alias}</p>
              <small>{user.email}</small>
            </div>
          </div>
        </section>

        <section className="appointment-panel" aria-labelledby="available-slots-title">
          <div className="panel-heading">
            <div><h3 id="available-slots-title">Horarios disponibles</h3><p>Elige una opción para reservar.</p></div>
            <button className="small-button" onClick={load} disabled={loading}>Actualizar</button>
          </div>
          {error && <Alert tone="error" action={<button className="small-button" onClick={load} disabled={loading}>Reintentar</button>}>{error}</Alert>}
          {notice && <Alert tone="success">{notice}</Alert>}
          {loading ? <LoadingList/> : slots.length ? <div className="slot-grid">
            {slots.map((slot) => <article className="live-slot" key={slot.id}>
              <span className="slot-day">{new Intl.DateTimeFormat('es-CL', { weekday: 'long', day: 'numeric', month: 'short' }).format(new Date(slot.starts_at))}</span>
              <strong>{new Intl.DateTimeFormat('es-CL', { hour: '2-digit', minute: '2-digit' }).format(new Date(slot.starts_at))}</strong>
              <small>{slot.service_label} · {slot.orientador_alias}</small>
              <button className="button button-primary slot-book" onClick={() => reserve(slot)} disabled={busyAction === `reserve:${slot.id}`}>
                {busyAction === `reserve:${slot.id}` ? 'Confirmando…' : 'Reservar horario'}
              </button>
            </article>)}
          </div> : <EmptyState icon="calendar" title="No hay horarios disponibles" detail="Vuelve a revisar más tarde o consulta los recursos de orientación."/>}
        </section>
      </div>

      <section className="appointment-panel" aria-labelledby="my-reservations-title">
        <div className="panel-heading"><div><h3 id="my-reservations-title">Mis reservas</h3><p>Consulta, cancela o cambia una hora pendiente.</p></div></div>
        {loading ? <LoadingList/> : activeReservations.length ? <div className="reservation-list">
          {activeReservations.map((reservation) => {
            const startsAt = new Date(reservation.slot.starts_at);
            const canChange = startsAt.getTime() - Date.now() >= 24 * 60 * 60 * 1000;
            return <article className="reservation-row" key={reservation.id}>
              <span className="reservation-date"><strong>{new Intl.DateTimeFormat('es-CL', { day: '2-digit' }).format(startsAt)}</strong><small>{new Intl.DateTimeFormat('es-CL', { month: 'short' }).format(startsAt)}</small></span>
              <span className="reservation-info"><strong>{reservation.slot.service_label}</strong><small>{formatDate(reservation.slot.starts_at)} · {reservation.slot.orientador_alias} · {reservation.state_label}</small></span>
              <div className="reservation-actions">
                {canChange ? <>
                  <button className="small-button" onClick={() => { setRescheduleId(rescheduleId === reservation.id ? '' : reservation.id); setReplacementSlotId(slots[0]?.id || ''); setConfirmingCancel(''); }}>Cambiar</button>
                  <button className="small-button danger" onClick={() => { setConfirmingCancel(confirmingCancel === reservation.id ? '' : reservation.id); setRescheduleId(''); }}>Cancelar</button>
                </> : <small>Fuera de plazo para cambios</small>}
              </div>
              {confirmingCancel === reservation.id && <div className="reschedule-inline">
                <span>¿Confirmas la cancelación de esta reserva?</span>
                <button className="small-button danger" onClick={() => cancel(reservation)} disabled={busyAction === `cancel:${reservation.id}`}>{busyAction === `cancel:${reservation.id}` ? 'Cancelando…' : 'Sí, cancelar'}</button>
                <button className="small-button" onClick={() => setConfirmingCancel('')}>Volver</button>
              </div>}
              {rescheduleId === reservation.id && <form className="reschedule-inline" onSubmit={(event) => { event.preventDefault(); reschedule(reservation); }}>
                <label>Nuevo horario<select value={replacementSlotId} onChange={(event) => setReplacementSlotId(event.target.value)} required>
                  <option value="">Selecciona un horario</option>
                  {slots.map((slot) => <option key={slot.id} value={slot.id}>{formatDate(slot.starts_at)} · {slot.service_label}</option>)}
                </select></label>
                <button className="button button-primary" disabled={!slots.length || busyAction === `reschedule:${reservation.id}`}>{busyAction === `reschedule:${reservation.id}` ? 'Cambiando…' : 'Confirmar cambio'}</button>
                <button type="button" className="small-button" onClick={() => setRescheduleId('')}>Volver</button>
              </form>}
            </article>;
          })}
        </div> : <EmptyState icon="calendar" title="Todavía no tienes reservas" detail="Cuando confirmes un horario, aparecerá aquí."/>}
      </section>

      {previousReservations.length > 0 && <section className="appointment-panel previous-reservations" aria-labelledby="previous-reservations-title">
        <div className="panel-heading"><div><h3 id="previous-reservations-title">Reservas anteriores</h3><p>Consulta el estado de tus solicitudes previas.</p></div></div>
        <div className="reservation-list">{previousReservations.map((reservation) => <article className="reservation-row" key={reservation.id}>
          <span className="reservation-date"><strong>{new Intl.DateTimeFormat('es-CL', { day: '2-digit' }).format(new Date(reservation.slot.starts_at))}</strong><small>{new Intl.DateTimeFormat('es-CL', { month: 'short' }).format(new Date(reservation.slot.starts_at))}</small></span>
          <span className="reservation-info"><strong>{reservation.slot.service_label}</strong><small>{formatDate(reservation.slot.starts_at)} · {reservation.state_label}</small></span>
        </article>)}</div>
      </section>}
    </>}
    <SupportStrip/>
  </main>;
}

function MoodPage({ user }) {
  const [instrument,setInstrument]=React.useState(null);const [history,setHistory]=React.useState([]);const [answers,setAnswers]=React.useState({});const [result,setResult]=React.useState(null);const [error,setError]=React.useState('');const [busy,setBusy]=React.useState(false);
  React.useEffect(()=>{if(user){api('/mood/instrument/').then(setInstrument).catch(e=>setError(e.message));api('/mood/history/').then(setHistory).catch(()=>{})}},[user]);
  const submit=async(event)=>{event.preventDefault();setBusy(true);setError('');try{const data=await api('/mood/instrument/',{method:'POST',body:{instrument_version:instrument.instrument.version,answers}});setResult(data);setHistory(await api('/mood/history/'))}catch(e){setError(e.message)}finally{setBusy(false)}};
  return <main className="page-shell content-width"><PageHeader title="Mi bienestar" description="Un espacio breve de reflexión personal, con resultados únicamente orientativos." status="Herramienta en revisión"/>{!user?<LoginGate title="Inicia sesión para acceder a tu espacio" onLogin={()=>navigate('login')}/>:<><div className="wellbeing-intro"><div className="wellbeing-copy"><span className="module-icon green"><Icon name="heart" size={23}/></span><h2>Un momento para ti.</h2><p>El cuestionario y sus reglas deben ser validados por profesionales antes de habilitarse. PIBE no entrega diagnósticos clínicos.</p><Alert tone="warning"><strong>La herramienta está deshabilitada.</strong> No respondas preguntas personales en este entorno.</Alert><div className="wellbeing-policy"><Icon name="shield" size={17}/><span>Los resultados aprobados se asociarían a tu perfil anónimo y solo tú podrías consultar tu historial.</span></div></div><div className="instrument-card"><div className="instrument-card-header"><div><span className="preview-caption">ESTADO DEL INSTRUMENTO</span><h3>{instrument?.enabled?'Instrumento aprobado':'Validación pendiente'}</h3></div><span className={`instrument-state ${instrument?.enabled?'available':''}`}>{instrument?.enabled?'Disponible':'Desactivado'}</span></div>{instrument?.enabled? <form onSubmit={submit} className="instrument-form">{instrument.instrument.questions.map((question,index)=><fieldset key={question.id}><legend><span>{String(index+1).padStart(2,'0')}</span>{question.text}</legend>{question.options.map(option=><label className="answer-option" key={option.id}><input type="radio" name={question.id} required checked={answers[question.id]===option.id} onChange={()=>setAnswers({...answers,[question.id]:option.id})}/><span>{option.label}</span></label>)}</fieldset>)}{error&&<Alert tone="error">{error}</Alert>}<button className="button button-primary" disabled={busy}>{busy?'Procesando…':'Ver resultado orientativo'}</button></form>:<div className="instrument-preview"><div className="preview-progress"><span/><span/><span/><i/></div><p className="preview-question">¿Cómo te has sentido con tus actividades de estudio?</p><div className="preview-options"><button disabled>Con tranquilidad</button><button disabled>Con algunos desafíos</button><button disabled>Con bastante exigencia</button></div><div className="preview-foot"><Icon name="lock" size={15}/> Preguntas ilustrativas. No se envían ni guardan respuestas.</div></div>}{result&&<Alert tone="success"><strong>Resultado orientativo: {result.band}.</strong> {result.recommendation}</Alert>}</div></div>{error&&!instrument&&<Alert tone="error">{error}</Alert>}<section className="history-section"><div className="dashboard-section-title"><div><h2>Mi historial</h2><p>Solo tú puedes consultar resultados asociados a tu perfil.</p></div></div>{history.length?<div className="history-list">{history.map(item=><div className="history-row" key={item.id}><span className="history-icon"><Icon name="heart" size={17}/></span><span><strong>{item.band}</strong><small>{new Intl.DateTimeFormat('es-CL',{dateStyle:'medium'}).format(new Date(item.submitted_at))} · instrumento {item.instrument_version}</small></span></div>)}</div>:<EmptyState icon="book" title="Aún no hay resultados guardados" detail="El historial aparecerá cuando exista un instrumento aprobado y habilitado."/>}</section></>}<SupportStrip/></main>;
}

function Forum({ user }) {
  const [posts,setPosts]=React.useState([]);const [filter,setFilter]=React.useState('Todas');const [loading,setLoading]=React.useState(true);const [error,setError]=React.useState('');const [notice,setNotice]=React.useState('');const [compose,setCompose]=React.useState(false);const [title,setTitle]=React.useState('');const [content,setContent]=React.useState('');const [category,setCategory]=React.useState('Acompañamiento');const [busy,setBusy]=React.useState(false);
  const load=React.useCallback(async()=>{setLoading(true);setError('');try{const data=await api(`/forum/posts/${filter!=='Todas'?`?category=${encodeURIComponent(filter)}`:''}`);setPosts(data)}catch(e){setPosts([]);setError(e.statusCode===0?'La API no está disponible. Inicia el backend para cargar las conversaciones.':e.message)}finally{setLoading(false)}},[filter]);
  React.useEffect(()=>{load()},[load]);
  const publish=async(e)=>{e.preventDefault();setBusy(true);setError('');try{await api('/forum/posts/',{method:'POST',body:{title,content,category}});setNotice('La publicación quedó en revisión. Se mostrará cuando el equipo la modere.');setCompose(false);setTitle('');setContent('');await load()}catch(err){setError(err.message)}finally{setBusy(false)}};
  const report=async(id)=>{try{await api(`/forum/posts/${id}/report/`,{method:'POST',body:{reason:'Solicito que el equipo revise esta publicación.'}});setNotice('El reporte fue enviado al equipo de moderación.')}catch(e){setError(e.message)}};
  return <main className="page-shell content-width"><PageHeader title="Comunidad estudiantil" description="Un espacio moderado para compartir ideas y conversar sobre la vida de estudiante." status="Participación con alias"/><Alert tone="info"><strong>Cuida tu privacidad:</strong> publica bajo tu alias y evita incluir nombres, correos, datos de contacto o información personal sensible.</Alert><div className="community-toolbar"><div><h2>Conversaciones para la vida estudiantil</h2><p>Preguntas e ideas de la comunidad.</p></div>{user?<button className="button button-primary" onClick={()=>setCompose(!compose)}><Icon name="chat" size={16}/>{compose?'Cerrar formulario':'Crear publicación'}</button>:<button className="button button-outline" onClick={()=>navigate('login')}>Iniciar sesión para participar</button>}</div>{notice&&<Alert tone="success">{notice}</Alert>}{error&&<Alert tone="error">{error}</Alert>}{compose&&<form className="compose-card" onSubmit={publish}><div className="compose-heading"><div><span className="preview-caption">NUEVA PUBLICACIÓN</span><h3>Comparte una idea o pregunta</h3></div><span className="moderation-label"><Icon name="lock" size={14}/> Se revisará antes de mostrarse</span></div><label>Tema<select value={category} onChange={e=>setCategory(e.target.value)}><option>Acompañamiento</option><option>Organización</option><option>Vida de campus</option></select></label><label>Título<input value={title} onChange={e=>setTitle(e.target.value)} minLength={8} maxLength={140} required placeholder="¿Qué te gustaría conversar?"/></label><label>Mensaje<textarea value={content} onChange={e=>setContent(e.target.value)} minLength={20} maxLength={1600} required rows={4} placeholder="Escribe sin incluir datos que te identifiquen."/></label><div className="compose-footer"><span>Se publicará con tu alias: <strong>{user?.alias}</strong></span><button className="button button-primary" disabled={busy}>{busy?'Enviando…':'Enviar para revisión'}</button></div></form>}
    <div className="forum-controls"><div className="filter-tabs" role="group" aria-label="Filtrar conversaciones">{['Todas','Organización','Vida de campus','Acompañamiento'].map(x=><button key={x} className={filter===x?'filter-tab selected':'filter-tab'} onClick={()=>setFilter(x)} aria-pressed={filter===x}>{x}</button>)}</div><span className="moderation-label"><Icon name="shield" size={14}/> Alias visibles · Revisión activa</span></div>{loading?<LoadingList/>:posts.length?<div className="forum-feed">{posts.map(post=><ForumThreadCard key={post.id} post={post} user={user} onReport={report} onError={setError} onNotice={setNotice}/>)}</div>:<EmptyState icon="chat" title="Todavía no hay conversaciones" detail={error?'Conecta el servicio y vuelve a cargar el foro.':'Sé parte de la primera conversación cuando el equipo habilite la participación.'}/>}<section className="community-guidelines"><h2>Una comunidad que se construye con respeto.</h2><p>Las publicaciones nuevas quedan pendientes de revisión. El equipo registra sus decisiones de moderación con acceso restringido.</p></section></main>;
}

function AdminPanel({ user }) {
  if(user?.role==='orientador') return <OrientationPanel user={user}/>;
  if(user?.role!=='admin_dae') return <main className="page-shell content-width"><PageHeader title="Panel DAE" description="Área de gestión protegida por rol."/><Alert tone="warning">Esta sección está disponible para cuentas de orientación o administración DAE.</Alert></main>;
  return <DaeAdminPanelV2 user={user}/>;
}

function DaeAdminPanelV2({ user }) {
  const [metrics,setMetrics]=React.useState(null);const [overview,setOverview]=React.useState(null);const [error,setError]=React.useState('');const [notice,setNotice]=React.useState('');const [loading,setLoading]=React.useState(true);const [section,setSection]=React.useState('resumen');
  const [posts,setPosts]=React.useState([]);const [postCount,setPostCount]=React.useState(0);const [postNext,setPostNext]=React.useState(null);const [postState,setPostState]=React.useState('all');const [postSearch,setPostSearch]=React.useState('');const [postQuery,setPostQuery]=React.useState('');const [postsLoading,setPostsLoading]=React.useState(false);
  const [reservations,setReservations]=React.useState([]);const [reservationCount,setReservationCount]=React.useState(0);const [reservationNext,setReservationNext]=React.useState(null);const [reservationState,setReservationState]=React.useState('all');const [reservationSearch,setReservationSearch]=React.useState('');const [reservationQuery,setReservationQuery]=React.useState('');const [reservationsLoading,setReservationsLoading]=React.useState(false);
  const loadSummary=React.useCallback(async()=>{setLoading(true);try{const [m,o]=await Promise.all([api('/admin/metrics/'),api('/admin/overview/')]);setMetrics(m);setOverview(o);setError('')}catch(e){setError(e.message)}finally{setLoading(false)}},[]);
  const loadPosts=React.useCallback(async(offset=0,append=false)=>{setPostsLoading(true);try{const query=new URLSearchParams({state:postState,q:postQuery,offset:String(offset)});const data=await api(`/admin/posts/?${query}`);setPosts(current=>append?[...current,...data.results]:data.results);setPostCount(data.count);setPostNext(data.next_offset);setError('')}catch(e){setError(e.message)}finally{setPostsLoading(false)}},[postState,postQuery]);
  const loadReservations=React.useCallback(async(offset=0,append=false)=>{setReservationsLoading(true);try{const query=new URLSearchParams({state:reservationState,q:reservationQuery,offset:String(offset)});const data=await api(`/admin/reservations/?${query}`);setReservations(current=>append?[...current,...data.results]:data.results);setReservationCount(data.count);setReservationNext(data.next_offset);setError('')}catch(e){setError(e.message)}finally{setReservationsLoading(false)}},[reservationState,reservationQuery]);
  React.useEffect(()=>{loadSummary()},[loadSummary]);
  React.useEffect(()=>{if(section==='publicaciones')loadPosts()},[section,loadPosts]);
  React.useEffect(()=>{if(section==='reservas')loadReservations()},[section,loadReservations]);
  const decide=async(post,state)=>{setError('');try{await api(`/admin/moderation/${post.id}/`,{method:'PATCH',body:{moderation_state:state,reason:state==='visible'?'Revisión completada según las normas vigentes.':'Contenido ocultado para revisión según las normas vigentes.'}});setNotice(state==='visible'?'Publicación visible.':'Publicación oculta.');await Promise.all([loadSummary(),loadPosts()])}catch(e){setError(e.message)}};
  const events=metrics?.aggregate_events||[];const max=Math.max(1,...events.map(x=>x.total));
  if(user?.role!=='admin_dae')return <main className="page-shell content-width"><PageHeader title="Panel DAE" description="Área de gestión protegida por rol."/><Alert tone="warning">Esta sección está disponible solo para cuentas de orientación o administración DAE.</Alert></main>;
  const tabs=[['resumen','Resumen'],['cuentas','Cuentas'],['publicaciones','Publicaciones'],['reservas','Reservas']];
  const forumStates=[['all','Todos los estados'],['pending','Pendiente'],['reported','Reportada'],['visible','Visible'],['hidden','Oculta'],['removed','Retirada']];
  const bookingStates=[['all','Todos los estados'],['pending','Pendiente'],['confirmed','Confirmada'],['cancelled','Cancelada'],['attended','Atendida'],['no_show','No asistió']];
  const stateText={pending:'Pendiente',reported:'Reportada',visible:'Visible',hidden:'Oculta',removed:'Retirada',confirmed:'Confirmada',cancelled:'Cancelada',attended:'Atendida',no_show:'No asistió'};
  const roleText={student:'Estudiantes',orientador:'Orientación',admin_dae:'Administración DAE'};
  return <main className="page-shell content-width"><PageHeader title="Panel de gestión" description="Seguimiento general de PIBE, con resguardo de la identidad de estudiantes." status="Acceso administrador DAE" action={<button className="button button-outline" disabled={!apiUrl('/admin/metrics/export.csv')} onClick={()=>{const url=apiUrl('/admin/metrics/export.csv');if(url)window.open(url,'_blank','noopener')}}><Icon name="download" size={16}/> Exportar informe</button>}/>{error&&<Alert tone="error">{error}</Alert>}{notice&&<Alert tone="success">{notice}</Alert>}{loading?<LoadingList/>:metrics&&overview&&<><section className="metrics-grid"><MetricCard icon="lock" label="Cuentas activas" value={overview.accounts.active} detail={`${overview.accounts.total} registradas en total`} tone="green"/><MetricCard icon="calendar" label="Reservas próximas" value={overview.slots.upcoming} detail={`${overview.slots.open} horarios abiertos`} tone="blue"/><MetricCard icon="chat" label="Por revisar" value={overview.forum.by_state.filter(x=>['pending','reported'].includes(x.state)).reduce((sum,x)=>sum+x.total,0)} detail="Publicaciones pendientes o reportadas" tone="yellow"/><MetricCard icon="heart" label="Autodiagnósticos" value={metrics.mood_result_count} detail="Total del mes, sin resultados individuales" tone="pink"/></section><nav className="admin-dashboard-tabs" aria-label="Secciones del panel DAE" role="tablist">{tabs.map(([id,label])=><button key={id} role="tab" aria-selected={section===id} className={section===id?'selected':''} onClick={()=>setSection(id)}>{label}</button>)}</nav>
    {section==='cuentas'&&<AdminAccountsDirectory overview={overview}/>}
    {section==='publicaciones'&&<section className="admin-panel-card admin-section-card"><div className="panel-heading"><div><span className="preview-caption">FORO Y MODERACIÓN</span><h3>Publicaciones</h3><p>{postCount} registros coinciden con los filtros.</p></div><span className="count-badge">{postCount}</span></div><form className="admin-filter-bar" onSubmit={event=>{event.preventDefault();setPostQuery(postSearch.trim())}}><label>Estado<select value={postState} onChange={event=>setPostState(event.target.value)}>{forumStates.map(([value,label])=><option value={value} key={value}>{label}</option>)}</select></label><label className="admin-search">Buscar<input value={postSearch} onChange={event=>setPostSearch(event.target.value)} placeholder="Título, contenido o categoría"/></label><button className="small-button" type="submit">Buscar</button></form>{postsLoading&&!posts.length?<LoadingList/>:posts.length?<div className="admin-record-list">{posts.map(post=><article className="admin-record" key={post.id}><div className="admin-record-heading"><span className="post-category">{post.category}</span><span className={`state-pill state-${post.moderation_state}`}>{stateText[post.moderation_state]||post.moderation_state}</span></div><strong>{post.title}</strong>{post.parent_title&&<small className="admin-reply-context">Respuesta a: {post.parent_title}</small>}<p>{post.content}</p><small>Alias público: {post.alias}</small><small>{new Intl.DateTimeFormat('es-CL',{dateStyle:'medium',timeStyle:'short'}).format(new Date(post.created_at))} · {post.report_count} reportes</small><div className="moderation-actions">{['pending','reported'].includes(post.moderation_state)&&<><button className="small-button" onClick={()=>decide(post,'visible')}>Aprobar</button><button className="small-button danger" onClick={()=>decide(post,'hidden')}>Ocultar</button></>}{post.moderation_state==='visible'&&<button className="small-button danger" onClick={()=>decide(post,'hidden')}>Ocultar</button>}{post.moderation_state==='hidden'&&<button className="small-button" onClick={()=>decide(post,'visible')}>Volver a mostrar</button>}</div></article>)}</div>:<EmptyState icon="chat" title="No hay publicaciones para mostrar" detail="Prueba con otro estado o término de búsqueda."/>}{postsLoading&&posts.length>0&&<p className="admin-loading-note">Cargando publicaciones…</p>}{postNext!==null&&<button className="button button-outline admin-more" onClick={()=>loadPosts(postNext,true)} disabled={postsLoading}>Cargar más publicaciones</button>}</section>}
    {section==='reservas'&&<section className="admin-panel-card admin-section-card"><div className="panel-heading"><div><span className="preview-caption">AGENDA</span><h3>Reservas</h3><p>{reservationCount} registros coinciden con los filtros.</p></div><span className="count-badge">{reservationCount}</span></div><form className="admin-filter-bar" onSubmit={event=>{event.preventDefault();setReservationQuery(reservationSearch.trim())}}><label>Estado<select value={reservationState} onChange={event=>setReservationState(event.target.value)}>{bookingStates.map(([value,label])=><option value={value} key={value}>{label}</option>)}</select></label><label className="admin-search">Buscar<input value={reservationSearch} onChange={event=>setReservationSearch(event.target.value)} placeholder="Servicio, referencia, nombre o correo"/></label><button className="small-button" type="submit">Buscar</button></form>{reservationsLoading&&!reservations.length?<LoadingList/>:reservations.length?<div className="admin-record-list">{reservations.map(item=><article className="admin-record reservation-record" key={item.id}><div className="admin-record-heading"><span className="post-category">Reserva · {item.reference}</span><span className={`state-pill state-${item.state}`}>{item.state_label}</span></div><strong>{item.service_label}</strong><p>{item.student_name} · {item.student_email}</p><p>{new Intl.DateTimeFormat('es-CL',{dateStyle:'full',timeStyle:'short'}).format(new Date(item.starts_at))}</p><small>Registrada el {new Intl.DateTimeFormat('es-CL',{dateStyle:'medium',timeStyle:'short'}).format(new Date(item.created_at))}</small></article>)}</div>:<EmptyState icon="calendar" title="No hay reservas para mostrar" detail="Prueba con otro estado o término de búsqueda."/>}{reservationsLoading&&reservations.length>0&&<p className="admin-loading-note">Cargando reservas…</p>}{reservationNext!==null&&<button className="button button-outline admin-more" onClick={()=>loadReservations(reservationNext,true)} disabled={reservationsLoading}>Cargar más reservas</button>}<p className="chart-note"><Icon name="shield" size={14}/>Nombre y correo se muestran solo en la gestión de citas; el foro conserva el alias anónimo.</p></section>}
    </>}</main>;
}

function AdminStateGroup({title,items}){return <div className="admin-state-group"><h4>{title}</h4>{items.map(item=><div className="admin-state-row" key={item.state}><span><i className={`state-dot state-${item.state}`}/>{item.label}</span><strong>{item.total}</strong></div>)}</div>}
function AdminRegistrationTrend({items}){const counts=new Map(items.map(item=>[String(item.month).slice(0,7),item.total]));const months=Array.from({length:6},(_,index)=>{const date=new Date();date.setDate(1);date.setMonth(date.getMonth()-5+index);const key=`${date.getFullYear()}-${String(date.getMonth()+1).padStart(2,'0')}`;return {key,date,total:counts.get(key)||0}});const max=Math.max(1,...months.map(item=>item.total));return <section className="admin-registration-trend" aria-label="Cuentas creadas en los últimos seis meses"><h4>Altas de cuenta · últimos seis meses</h4><div>{months.map(item=><article key={item.key}><strong>{item.total}</strong><i style={{height:`${Math.max(5,item.total/max*68)}px`}}/><small>{new Intl.DateTimeFormat('es-CL',{month:'short'}).format(item.date)}</small></article>)}</div></section>}

function AdminAccountsDirectory({overview}){
  const [accounts,setAccounts]=React.useState([]);const [count,setCount]=React.useState(0);const [next,setNext]=React.useState(null);const [state,setState]=React.useState('all');const [search,setSearch]=React.useState('');const [queryText,setQueryText]=React.useState('');const [loading,setLoading]=React.useState(false);const roleText={student:'Estudiantes',orientador:'Orientación',admin_dae:'Administración DAE'};
  const load=React.useCallback(async(offset=0,append=false)=>{setLoading(true);try{const query=new URLSearchParams({state,q:queryText,offset:String(offset)});const data=await api(`/admin/accounts/?${query}`);setAccounts(current=>append?[...current,...data.results]:data.results);setCount(data.count);setNext(data.next_offset)}catch(e){throw e}finally{setLoading(false)}},[state,queryText]);
  React.useEffect(()=>{load().catch(()=>{})},[load]);
  return <section className="admin-panel-card admin-section-card"><div className="panel-heading"><div><span className="preview-caption">ACCESO Y REGISTRO</span><h3>Seguimiento de cuentas</h3><p>Estado de acceso, verificación y altas recientes.</p></div><span className="count-badge">{overview.accounts.total}</span></div><div className="admin-account-stats"><article><span>Cuentas activas</span><strong>{overview.accounts.active}</strong></article><article><span>Inactivas</span><strong>{overview.accounts.inactive}</strong></article><article><span>Correo verificado</span><strong>{overview.accounts.verified}</strong></article><article><span>Pendientes de verificación</span><strong>{overview.accounts.pending_verification}</strong></article><article><span>Nuevas en los últimos 30 días</span><strong>{overview.accounts.created_last_30_days}</strong></article></div><AdminRegistrationTrend items={overview.accounts.registrations_by_month}/><div className="admin-role-summary"><h4>Cuentas por rol</h4>{overview.accounts.by_role.map(item=><span key={item.role}>{roleText[item.role]||item.role}<strong>{item.total}</strong></span>)}</div><div className="admin-directory-heading"><div><h4>Directorio de cuentas</h4><p>Nombre y correo para la gestión de acceso. Esta información no aparece en el foro ni en los indicadores exportados.</p></div><span className="count-badge">{count}</span></div><form className="admin-filter-bar" onSubmit={event=>{event.preventDefault();setQueryText(search.trim())}}><label>Estado<select value={state} onChange={event=>setState(event.target.value)}><option value="all">Todas</option><option value="active">Activas</option><option value="inactive">Inactivas</option><option value="unverified">Correo pendiente</option></select></label><label className="admin-search">Buscar<input value={search} onChange={event=>setSearch(event.target.value)} placeholder="Nombre o correo"/></label><button className="small-button" type="submit">Buscar</button></form>{loading&&!accounts.length?<LoadingList/>:accounts.length?<div className="admin-record-list">{accounts.map(account=><article className="admin-record account-record" key={account.id}><div><strong>{account.name}</strong><a href={`mailto:${account.email}`}>{account.email}</a></div><span>{roleText[account.role]||account.role}</span><span className={`state-pill ${account.is_active?'state-active':'state-inactive'}`}>{!account.is_active?'Inactiva':account.email_verified?'Activa · correo verificado':'Pendiente de verificación'}</span><small>Creada el {new Intl.DateTimeFormat('es-CL',{dateStyle:'medium'}).format(new Date(account.created_at))}</small></article>)}</div>:<EmptyState icon="lock" title="No hay cuentas para mostrar" detail="Prueba con otro estado o término de búsqueda."/>}{loading&&accounts.length>0&&<p className="admin-loading-note">Cargando cuentas…</p>}{next!==null&&<button className="button button-outline admin-more" onClick={()=>load(next,true)} disabled={loading}>Cargar más cuentas</button>}<p className="chart-note"><Icon name="shield" size={14}/>Acceso restringido a administración DAE. Las publicaciones de la comunidad siguen usando apodos.</p></section>;
}

function OrientationPanel({ user }) {
  const [slots,setSlots]=React.useState([]);const [reservations,setReservations]=React.useState([]);const [loading,setLoading]=React.useState(true);const [busy,setBusy]=React.useState(false);const [error,setError]=React.useState('');const [notice,setNotice]=React.useState('');
  const [start,setStart]=React.useState('');const [end,setEnd]=React.useState('');const [label,setLabel]=React.useState('Orientación psicoacadémica');
  const load=React.useCallback(async()=>{setLoading(true);try{const [s,r]=await Promise.all([api('/slots/staff/'),api('/staff/reservations/')]);setSlots(s);setReservations(r);setError('')}catch(e){setError(e.message)}finally{setLoading(false)}},[]);
  React.useEffect(()=>{load()},[load]);
  const createSlot=async(e)=>{e.preventDefault();setBusy(true);setError('');setNotice('');try{await api('/slots/',{method:'POST',body:{starts_at:new Date(start).toISOString(),ends_at:new Date(end).toISOString(),service_label:label}});setNotice('Horario publicado en la agenda.');setStart('');setEnd('');await load()}catch(e){setError(e.message)}finally{setBusy(false)}};
  const mark=async(item,state)=>{setError('');try{await api(`/staff/reservations/${item.id}/`,{method:'PATCH',body:{state}});setNotice(state==='attended'?'Asistencia registrada.':'Inasistencia registrada.');await load()}catch(e){setError(e.message)}};
  const toggle=async(slot)=>{setError('');try{await api(`/slots/staff/${slot.id}/`,{method:'PATCH',body:{is_open:!slot.is_open}});setNotice(slot.is_open?'Horario cerrado.':'Horario abierto.');await load()}catch(e){setError(e.message)}};
  return <main className="page-shell content-width"><PageHeader title="Agenda de orientación" description="Publica horarios y registra la asistencia de las reservas asignadas a tu cuenta." status={`Sesión de ${user.alias}`}/>{error&&<Alert tone="error">{error}</Alert>}{notice&&<Alert tone="success">{notice}</Alert>}<section className="orientation-grid"><div className="admin-panel-card"><div className="panel-heading"><div><span className="preview-caption">NUEVA DISPONIBILIDAD</span><h3>Publicar un horario</h3></div><span className="module-icon green"><Icon name="calendar" size={18}/></span></div><form className="compose-card slot-form" onSubmit={createSlot}><label>Tipo de orientación<input value={label} onChange={e=>setLabel(e.target.value)} required maxLength={80}/></label><div className="slot-datetime"><label>Inicio<input type="datetime-local" value={start} onChange={e=>setStart(e.target.value)} required/></label><label>Término<input type="datetime-local" value={end} onChange={e=>setEnd(e.target.value)} required/></label></div><button className="button button-primary" disabled={busy}>{busy?'Publicando…':'Publicar horario'} <Icon name="arrow" size={16}/></button></form></div><div className="admin-panel-card"><div className="panel-heading"><div><span className="preview-caption">TU AGENDA</span><h3>Horarios publicados</h3></div><span className="count-badge">{slots.length}</span></div>{loading?<LoadingList/>:slots.length?<div className="staff-list">{slots.map(slot=><article className="staff-row" key={slot.id}><span className="staff-date"><Icon name="calendar" size={18}/></span><div><strong>{formatDate(slot.starts_at)}</strong><small>{slot.service_label} · {slot.is_open?'Disponible':'Cerrado'}</small></div><button className="small-button" onClick={()=>toggle(slot)}>{slot.is_open?'Cerrar':'Abrir'}</button></article>)}</div>:<EmptyState icon="calendar" title="Todavía no hay horarios" detail="Publica una disponibilidad para que estudiantes puedan reservarla."/>}</div></section><section className="admin-panel-card staff-reservations"><div className="panel-heading"><div><span className="preview-caption">SEGUIMIENTO</span><h3>Reservas asignadas</h3></div><span className="count-badge">{reservations.length}</span></div>{loading?<LoadingList/>:reservations.length?<div className="moderation-list">{reservations.map(item=><article className="moderation-item" key={item.id}><span className="post-category">{item.service_label}</span><strong>{formatDate(item.starts_at)}</strong><p>Estudiante: {item.student_name} · {item.student_email} · Estado: {reservationLabel(item.state)}</p>{item.state==='confirmed'&&<div className="moderation-actions"><button className="small-button" onClick={()=>mark(item,'attended')}>Marcar asistencia</button><button className="small-button danger" onClick={()=>mark(item,'no_show')}>Marcar inasistencia</button></div>}</article>)}</div>:<EmptyState icon="check" title="Sin reservas por ahora" detail="Las reservas muestran el nombre y el correo necesarios para coordinar cada cita."/>}</section><section className="admin-footnote"><Icon name="shield" size={17}/><p>La agenda muestra el nombre y correo necesarios para coordinar cada cita. No vincula la reserva con el historial de bienestar.</p></section></main>;
}

function reservationLabel(state){return ({pending:'Pendiente',confirmed:'Confirmada',cancelled:'Cancelada',attended:'Atendida',no_show:'No asistió'})[state]||state}

function MetricCard({icon,label,value,detail,tone}){return <article className="metric-card"><span className={`metric-icon ${tone}`}><Icon name={icon} size={18}/></span><span className="metric-label">{label}</span><strong className="metric-value">{value}</strong><small>{detail}</small></article>}
function metricLabel(kind){return ({session:'Sesiones',mood_started:'Autodiagnósticos iniciados',mood_completed:'Autodiagnósticos finalizados',booking_opened:'Agendamiento consultado',booking_created:'Reservas creadas',forum_opened:'Foro consultado'})[kind]||kind}

function LoginGate({title,onLogin}){return <section className="login-gate"><span className="gate-icon"><Icon name="lock" size={22}/></span><div><h2>{title}</h2><p>Tu cuenta protege el acceso a reservas y al historial de bienestar.</p></div><button className="button button-primary" onClick={onLogin}>Iniciar sesión <Icon name="arrow" size={16}/></button></section>}
function EmptyState({icon,title,detail}){return <div className="empty-state"><span><Icon name={icon} size={20}/></span><strong>{title}</strong><p>{detail}</p></div>}
function LoadingList(){return <div className="loading-list" aria-label="Cargando"><i/><i/><i/></div>}
function formatDate(value){return new Intl.DateTimeFormat('es-CL',{weekday:'short',day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'}).format(new Date(value))}

function SupportStrip(){return <section className="support-strip" aria-labelledby="support-title"><div className="support-symbol"><Icon name="heart" size={21}/></div><div className="support-copy"><h2 id="support-title">¿Necesitas ayuda inmediata?</h2><p>Si estás viviendo una crisis relacionada con el suicidio, puedes llamar gratis desde un celular a la línea *4141, disponible todos los días, las 24 horas. Para orientación de salud, Salud Responde atiende en el 600 360 7777.</p><small>Canales oficiales de Chile · PIBE no entrega atención de emergencia.</small><small className="official-links">Información oficial: <a href="https://www.minsal.cl/linea-de-atencion-4141-no-estas-solo-no-estas-sola/" target="_blank" rel="noreferrer">Línea *4141</a> · <a href="https://saludresponde.minsal.cl/preguntas-frecuentes-de-nuestro-servicio/" target="_blank" rel="noreferrer">Salud Responde</a></small></div><div className="support-links"><a href="tel:*4141">Llamar al *4141 <Icon name="arrow" size={15}/></a><a href="tel:6003607777">Salud Responde <Icon name="arrow" size={15}/></a></div></section>}

function Footer(){return <footer className="site-footer"><div className="content-width footer-inner"><div className="footer-brand"><Brand/><p>Una plataforma propuesta para reunir recursos de bienestar estudiantil.</p></div><div className="footer-links"><span>Explora</span>{nav.slice(1).map(([id,label])=><button key={id} onClick={()=>navigate(id)}>{label}</button>)}</div><div className="footer-disclaimer"><span>Sobre PIBE</span><p>Prototipo académico independiente. No es un servicio institucional en operación ni usa el inicio de sesión oficial de INACAP.</p></div></div><div className="content-width footer-bottom"><span>PIBE · Proyecto de título</span><span>Orientación voluntaria · Privacidad desde el diseño</span></div></footer>}

function App(){
  const [page,setPage]=React.useState(getPage);const [user,setUser]=React.useState(null);const [apiReady,setApiReady]=React.useState(null);const [authNotice,setAuthNotice]=React.useState('');
  React.useEffect(()=>{const update=()=>setPage(getPage());window.addEventListener('hashchange',update);return()=>window.removeEventListener('hashchange',update)},[]);
  React.useEffect(()=>{document.documentElement.scrollTop=0;document.body.scrollTop=0;document.title=`${names[page]||'PIBE'} · Bienestar estudiantil`},[page]);
  React.useEffect(()=>{let alive=true;api('/health/').then(()=>{if(alive)setApiReady(true)}).catch(()=>{if(alive)setApiReady(false)});api('/auth/me/').then(result=>{if(alive)setUser(result.user)}).catch(()=>{});return()=>{alive=false}},[]);
  React.useEffect(()=>{const result=new URLSearchParams(window.location.search).get('verification');if(result==='success')setAuthNotice('Verificación confirmada. Ya puedes iniciar sesión.');if(result==='invalid')setAuthNotice('El enlace venció o ya fue utilizado. Solicita uno nuevo.');if(result)history.replaceState(null,'',`${window.location.pathname}#login`)},[]);
  const loginUser=(next)=>{setUser(next);setAuthNotice('');navigate('inicio')};
  const logoutUser=async()=>{try{await api('/auth/logout/',{method:'POST'})}catch{}setUser(null);navigate('inicio')};
  let view;
  if(page==='login')view=<LoginPage onLogin={loginUser} notice={authNotice}/>;
  else if(page==='recursos')view=<Resources/>;
  else if(page==='autodiagnostico')view=<MoodPage user={user}/>;
  else if(page==='agenda')view=<Appointments user={user}/>;
  else if(page==='comunidad')view=<Forum user={user}/>;
  else if(page==='panel')view=<AdminPanel user={user}/>;
  else view=<Home user={user} apiReady={apiReady}/>;
  return <><a className="skip-link" href="#main-content">Saltar al contenido</a><Header page={page} user={user} apiReady={apiReady} onLogout={logoutUser}/><div id="main-content">{view}</div><DemoNotice apiReady={apiReady}/><Footer/></>;
}

createRoot(document.getElementById('root')).render(<React.StrictMode><App/></React.StrictMode>);
