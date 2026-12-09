document.addEventListener('DOMContentLoaded', function () {
  const cookieEntry = 'gn_cookies_accepted=1';
  const banner = document.getElementById('gn-cookie-banner');
  const acceptBtn = document.getElementById('gn-cookie-accept');

  if (!banner || !acceptBtn) {
    return;
  }

  if (!document.cookie.split('; ').includes(cookieEntry)) {
    banner.classList.add('is-visible');
  }

  acceptBtn.addEventListener('click', function () {
    document.cookie = cookieEntry + '; max-age=31536000; path=/; SameSite=Lax';
    banner.classList.remove('is-visible');
  });
});
