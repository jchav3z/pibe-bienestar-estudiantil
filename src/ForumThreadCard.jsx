import React from 'react';
import { api } from './api';

export default function ForumThreadCard({ post, user, onReport, onError, onNotice }) {
  const [expanded, setExpanded] = React.useState(false);
  const [replies, setReplies] = React.useState([]);
  const [loaded, setLoaded] = React.useState(false);
  const [loading, setLoading] = React.useState(false);
  const [draft, setDraft] = React.useState('');
  const [busy, setBusy] = React.useState(false);

  const toggleReplies = async () => {
    const next = !expanded;
    setExpanded(next);
    if (!next || loaded || loading) return;

    setLoading(true);
    try {
      setReplies(await api(`/forum/posts/${post.id}/replies/`));
      setLoaded(true);
    } catch (error) {
      onError(error.message);
    } finally {
      setLoading(false);
    }
  };

  const submitReply = async (event) => {
    event.preventDefault();
    setBusy(true);
    try {
      const result = await api(`/forum/posts/${post.id}/replies/`, {
        method: 'POST',
        body: { content: draft },
      });
      setDraft('');
      onNotice(result.detail || 'La respuesta quedó pendiente de moderación.');
    } catch (error) {
      onError(error.message);
    } finally {
      setBusy(false);
    }
  };

  const replyCount = Number(post.replies_count || 0);

  return (
    <article className="forum-post">
      <div className="post-top">
        <span className="post-category">{post.category}</span>
        <span className="post-time">
          {new Intl.DateTimeFormat('es-CL', { dateStyle: 'medium' }).format(new Date(post.created_at))}
        </span>
      </div>
      <h3>{post.title}</h3>
      <p>{post.content}</p>
      <div className="post-bottom">
        <span className="post-alias">
          <span className="alias-avatar">{post.alias.slice(0, 1)}</span>
          {post.alias}
        </span>
        <button className="post-report" onClick={() => onReport(post.id)}>Reportar</button>
      </div>
      <button
        className="thread-toggle"
        type="button"
        aria-expanded={expanded}
        aria-controls={`thread-${post.id}`}
        onClick={toggleReplies}
      >
        {expanded ? 'Ocultar conversación' : `Ver conversación · ${replyCount} ${replyCount === 1 ? 'respuesta' : 'respuestas'}`}
      </button>
      {expanded && (
        <section className="thread-replies" id={`thread-${post.id}`} aria-label={`Respuestas a ${post.title}`}>
          {loading ? <p className="reply-empty">Cargando respuestas…</p> : null}
          {!loading && replies.map((reply) => (
            <article className="thread-reply" key={reply.id}>
              <p>{reply.content}</p>
              <div className="thread-reply-meta">
                <span className="alias-avatar">{reply.alias.slice(0, 1)}</span>
                <strong>{reply.alias}</strong>
                <span>·</span>
                <time dateTime={reply.created_at}>
                  {new Intl.DateTimeFormat('es-CL', { dateStyle: 'medium' }).format(new Date(reply.created_at))}
                </time>
              </div>
            </article>
          ))}
          {!loading && replies.length === 0 ? (
            <p className="reply-empty">Todavía no hay respuestas. Puedes iniciar la conversación.</p>
          ) : null}
          {user ? (
            <form className="reply-form" onSubmit={submitReply}>
              <label htmlFor={`reply-${post.id}`}>Responder a esta publicación
                <textarea
                  id={`reply-${post.id}`}
                  value={draft}
                  onChange={(event) => setDraft(event.target.value)}
                  minLength={8}
                  maxLength={1000}
                  required
                  placeholder="Escribe con respeto y evita compartir datos personales."
                />
              </label>
              <div className="reply-form-footer">
                <span>Responderás con el alias <strong>{user.alias}</strong>. La respuesta se revisará antes de publicarse.</span>
                <button className="button button-primary" disabled={busy || draft.trim().length < 8}>
                  {busy ? 'Enviando…' : 'Enviar respuesta'}
                </button>
              </div>
            </form>
          ) : (
            <p className="reply-login-note">
              <button type="button" onClick={() => { window.location.hash = '#login'; }}>Inicia sesión</button> para responder con tu alias.
            </p>
          )}
        </section>
      )}
    </article>
  );
}
