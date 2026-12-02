// Latest LinkedIn posts. To add one, put it at the top of data/linkedin-posts.json.
(() => {
  const grid = document.getElementById('posts-grid');
  if (!grid) return;
  fetch('data/linkedin-posts.json').then((r) => r.ok && r.json()).then((posts) => {
    if (!Array.isArray(posts) || !posts.length) return;
    posts.slice().sort((a, b) => b.date.localeCompare(a.date)).slice(0, 3).forEach((p) => {
      const a = document.createElement('a');
      a.className = 'post-card';
      a.href = p.url;
      a.target = '_blank';
      a.rel = 'noopener';
      if (p.image) {
        const img = document.createElement('img');
        img.src = p.image;
        img.alt = '';
        img.loading = 'lazy';
        a.append(img);
      }
      const body = document.createElement('div');
      body.className = 'post-body';
      const date = document.createElement('span');
      date.className = 'post-date';
      date.textContent = new Date(p.date + 'T12:00:00').toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric' });
      const text = document.createElement('p');
      text.className = 'post-text';
      text.textContent = p.text;
      const link = document.createElement('span');
      link.className = 'post-link';
      link.textContent = 'Read on LinkedIn';
      body.append(date, text, link);
      a.append(body);
      grid.append(a);
    });
    document.getElementById('posts').hidden = false;
  }).catch(() => {});
})();
