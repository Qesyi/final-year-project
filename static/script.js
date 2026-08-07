// Language toggle functionality
let currentLanguage = 'en';

async function translateText(text, targetLang) {
    try {
        const prefixMatch = text.match(/^(\d+\.\s*)/);
        const prefix = prefixMatch ? prefixMatch[1] : '';
        const cleanText = prefix ? text.replace(prefix, '') : text;
        const response = await fetch(
            `https://api.mymemory.translated.net/get?q=${encodeURIComponent(cleanText)}&langpair=en|${targetLang}`
        );
        const data = await response.json();
        return prefix + data.responseData.translatedText;
    } catch (error) {
        return text;
    }
}

async function toggleLanguage() {
    currentLanguage = currentLanguage === 'en' ? 'ru' : 'en';
    const langElement = document.getElementById('current-lang');
    if (langElement) langElement.textContent = currentLanguage.toUpperCase();

    const elements = document.querySelectorAll('[data-en]');

    if (currentLanguage === 'ru') {
        for (const element of elements) {
            const originalText = element.getAttribute('data-en');
            if (originalText && originalText.length > 0) {
                const translated = await translateText(originalText, 'ru');
                if (element.children.length === 0) {
                    element.textContent = translated;
                } else {
                    for (const node of element.childNodes) {
                        if (node.nodeType === 3 && node.textContent.trim()) {
                            node.textContent = translated;
                            break;
                        }
                    }
                }
            }
        }
    } else {
        elements.forEach(element => {
            const originalText = element.getAttribute('data-en');
            if (element.children.length === 0) {
                element.textContent = originalText;
            } else {
                for (const node of element.childNodes) {
                    if (node.nodeType === 3 && node.textContent.trim()) {
                        node.textContent = originalText;
                        break;
                    }
                }
            }
        });
    }
    localStorage.setItem('language', currentLanguage);
}

// Load saved language preference
window.addEventListener('DOMContentLoaded', () => {
    const savedLang = localStorage.getItem('language');
    if (savedLang && savedLang !== 'en') { currentLanguage = 'en'; toggleLanguage(); }
});

// ── Scroll Elements ───────────────────────────────────────────
const header = document.querySelector('header');
const animatedLogo = document.querySelector('.animated-logo');
const featuresSection = document.querySelector('#features');
const featureCards = document.querySelectorAll('.feature-card');
const floatingBtn = document.querySelector('.floating-cta-btn');
const ctaSection = document.querySelector('#cta');
const heroPizza = document.querySelector('.hero-pizza');
const heroSloganLeft = document.querySelector('.hero-slogan-left');
const heroSloganRight = document.querySelector('.hero-slogan-right');

function handleScroll() {
    const scrollY = window.scrollY;
    const viewportHeight = window.innerHeight;

    // Parallax
    if (scrollY < viewportHeight) {
        if (heroPizza) {
            heroPizza.style.transform = `translate(-50%, calc(-50% + ${scrollY * 0.3}px)) rotate(${scrollY * 0.05}deg)`;
        }
        const fadeProgress = 1 - (scrollY / viewportHeight);
        if (heroSloganLeft) {
            heroSloganLeft.style.transform = `translateY(${scrollY * -0.15}px)`;
            heroSloganLeft.style.opacity = fadeProgress;
        }
        if (heroSloganRight) {
            heroSloganRight.style.transform = `translateY(${scrollY * 0.15}px)`;
            heroSloganRight.style.opacity = fadeProgress;
        }
    }

    // Navbar dark mode
    if (header && featuresSection) {
        const featuresRect = featuresSection.getBoundingClientRect();
        if (featuresRect.top <= header.offsetHeight && featuresRect.bottom >= 0) {
            header.classList.add('navbar-dark');
        } else {
            header.classList.remove('navbar-dark');
        }
    }

    // ── Logo shrink into navbar ───────────────────────────────
    if (animatedLogo) {
        const logoScreenPosition = window.innerHeight * 0.45;
        const distanceToLogo = logoScreenPosition - scrollY;
        const animationRange = 600;
        const shrinkProgress = Math.max(0, Math.min(1, 1 - (distanceToLogo / animationRange)));
        const easedProgress = shrinkProgress < 0.5
            ? 4 * shrinkProgress * shrinkProgress * shrinkProgress
            : 1 - Math.pow(-2 * shrinkProgress + 2, 3) / 2;
        const startSize = 200;
        const endSize = 50;
        const currentSize = startSize - (easedProgress * (startSize - endSize));

        if (distanceToLogo > 30) {
            animatedLogo.style.position = 'fixed';
            animatedLogo.style.top = '45vh';
            animatedLogo.style.left = '50%';
            animatedLogo.style.transform = 'translate(-50%, -50%)';
            animatedLogo.style.width = `${currentSize}px`;
            animatedLogo.style.height = `${currentSize}px`;
            animatedLogo.style.zIndex = '9999';
        } else {
            animatedLogo.style.position = 'fixed';
            animatedLogo.style.top = '2vh';
            animatedLogo.style.left = '50%';
            animatedLogo.style.transform = 'translateX(-50%)';
            animatedLogo.style.width = `${endSize}px`;
            animatedLogo.style.height = `${endSize}px`;
            animatedLogo.style.zIndex = '2000';
        }
    }

    // Feature cards animation
    if (featuresSection && featureCards.length > 0) {
        const featuresRect = featuresSection.getBoundingClientRect();
        const sectionHeight = featuresSection.offsetHeight;
        const isFullyInView = featuresRect.top <= 0 && featuresRect.bottom >= viewportHeight;
        if (!isFullyInView && featuresRect.top > 0) {
            featureCards.forEach(card => {
                card.style.opacity = 0;
                if (card.classList.contains('animate-left')) card.style.transform = 'translateX(-100px)';
                else if (card.classList.contains('animate-down')) card.style.transform = 'translateY(-100px)';
                else if (card.classList.contains('animate-right')) card.style.transform = 'translateX(100px)';
            });
        } else {
            const scrollStart = viewportHeight;
            const scrollEnd = sectionHeight;
            const scrollDistance = scrollEnd - scrollStart;
            const currentScroll = viewportHeight - featuresRect.top;
            const scrollProgress = Math.max(0, Math.min(1, (currentScroll - scrollStart) / scrollDistance));
            featureCards.forEach((card, index) => {
                const cardProgress = Math.max(0, Math.min(1, (scrollProgress - index * 0.25) / 0.3));
                card.style.opacity = cardProgress;
                if (card.classList.contains('animate-left')) card.style.transform = `translateX(${-100 + cardProgress * 100}px)`;
                else if (card.classList.contains('animate-down')) card.style.transform = `translateY(${-100 + cardProgress * 100}px)`;
                else if (card.classList.contains('animate-right')) card.style.transform = `translateX(${100 - cardProgress * 100}px)`;
            });
        }
    }

    // ── Floating button — hidden in hero and CTA ──────────────
    if (floatingBtn) {
        const ctaRect = ctaSection ? ctaSection.getBoundingClientRect() : null;
        const inHero = scrollY < viewportHeight * 0.8;
        const inCta = ctaRect && ctaRect.top < viewportHeight && ctaRect.bottom > 0;

        if (inHero || inCta) {
            floatingBtn.style.opacity = '0';
            floatingBtn.style.pointerEvents = 'none';
        } else {
            floatingBtn.style.opacity = '1';
            floatingBtn.style.pointerEvents = 'auto';
        }
    }

    // CTA animation
    if (ctaSection) {
        const ctaRect = ctaSection.getBoundingClientRect();
        const ctaHeading = document.querySelector('.cta-heading');
        const ctaText = document.querySelector('.cta-text');
        const ctaButton = document.querySelector('.cta-btn-main');
        const centerProgress = Math.max(0, 1 - Math.abs(ctaRect.top + ctaRect.height / 2 - viewportHeight / 2) / (viewportHeight / 2));
        const hasScrolledPast = ctaRect.top < 0;

        if (ctaHeading && ctaText && ctaButton) {
            if (ctaRect.bottom > 0 && ctaRect.top < viewportHeight && !hasScrolledPast) {
                const hp = Math.max(0, Math.min(1, centerProgress * 1.5));
                ctaHeading.style.opacity = hp;
                ctaHeading.style.transform = `translateY(${-100 + hp * 100}px)`;
                ctaHeading.style.transition = 'opacity 0.8s cubic-bezier(0.34, 1.56, 0.64, 1), transform 0.8s cubic-bezier(0.34, 1.56, 0.64, 1)';
                const tp = Math.max(0, Math.min(1, Math.max(0, centerProgress - 0.2) * 1.5));
                ctaText.style.opacity = tp;
                ctaText.style.transform = `translateY(${100 - tp * 100}px)`;
                ctaText.style.transition = 'opacity 0.8s cubic-bezier(0.34, 1.56, 0.64, 1), transform 0.8s cubic-bezier(0.34, 1.56, 0.64, 1)';
                const bp = Math.max(0, Math.min(1, Math.max(0, centerProgress - 0.4) * 1.8));
                ctaButton.style.opacity = bp;
                ctaButton.style.transform = `scale(${0.3 + bp * 0.7})`;
                ctaButton.style.transition = 'opacity 0.8s ease, transform 0.9s cubic-bezier(0.68, -0.55, 0.27, 1.55)';
            } else if (hasScrolledPast) {
                ctaHeading.style.opacity = ctaText.style.opacity = ctaButton.style.opacity = '1';
                ctaHeading.style.transform = ctaText.style.transform = 'translateY(0px)';
                ctaButton.style.transform = 'scale(1)';
            } else {
                ctaHeading.style.opacity = ctaText.style.opacity = ctaButton.style.opacity = '0';
                ctaHeading.style.transform = 'translateY(-100px)';
                ctaText.style.transform = 'translateY(100px)';
                ctaButton.style.transform = 'scale(0.3)';
            }
        }
    }
}

let ticking = false;
window.addEventListener('scroll', () => {
    if (!ticking) {
        window.requestAnimationFrame(() => { handleScroll(); ticking = false; });
        ticking = true;
    }
});

handleScroll();

window.addEventListener('load', () => {
    const hero = document.querySelector('.hero');
    if (hero) hero.classList.add('loaded');
});

// ── Page transitions ──────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    document.querySelectorAll('a').forEach(link => {
        link.addEventListener('click', function(e) {
            if (this.hostname === window.location.hostname && !this.hasAttribute('onclick') && this.href && !this.href.includes('#')) {
                e.preventDefault();
                const href = this.href;
                document.body.style.opacity = '0';
                document.body.style.transform = 'translateY(10px)';
                document.body.style.transition = 'opacity 0.3s ease, transform 0.3s ease';
                setTimeout(() => window.location.href = href, 300);
            }
        });
    });
});

// ── Page Loader ───────────────────────────────────────────────
window.addEventListener('load', () => {
    const loader = document.getElementById('pageLoader');
    const loaderLogo = document.getElementById('loaderLogo');
    const mainLogo = document.querySelector('.animated-logo');
    if (!loader) return;

    setTimeout(() => {
        loaderLogo.style.animation = 'none';
        loaderLogo.getBoundingClientRect();
        loaderLogo.style.transition = 'transform 0.8s cubic-bezier(0.76, 0, 0.24, 1), opacity 0.6s ease';
        loaderLogo.style.transform = 'translate(-50%, -50%) scale(4)';
        loaderLogo.style.opacity = '0';

        setTimeout(() => {
            loader.classList.add('reveal');
        }, 150);

        setTimeout(() => {
            loader.style.display = 'none';
            loaderLogo.style.display = 'none';
            handleScroll();
            if (mainLogo) mainLogo.classList.add('visible');
        }, 1300);

    }, 1200);
});