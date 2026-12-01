"""Collision helpers for player projectiles and enemies."""


def bullet_hits(bullets, enemies):
    """Resolve each projectile against at most one enemy.

    Crucially, destroyed enemies are removed from every sprite group here;
    previously their HP reached zero but they remained alive on screen.
    Returns (enemy, destroyed) pairs so the game can award score/effects.
    """
    hits = []
    for bullet in list(bullets):
        if not bullet.alive():
            continue
        for enemy in list(enemies):
            if not enemy.alive():
                continue
            # A slightly forgiving hitbox helps narrow retro projectiles connect.
            if bullet.rect.colliderect(enemy.rect.inflate(6, 6)):
                bullet.kill()
                destroyed = enemy.take_damage(getattr(bullet, "damage", 1))
                hits.append((enemy, destroyed))
                if destroyed:
                    enemy.kill()
                break
    return hits
