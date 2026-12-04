"""Continuous collision helpers for fast projectiles."""


def swept_bullet_hits_rect(bullet, rect, padding=3):
    """Test the complete projectile path this frame, not only its final rect.

    This prevents tunnelling when a fast bullet crosses a small enemy between
    two frames. The projectile centre segment is tested against an expanded
    target rectangle to account for projectile width/height.
    """
    target = rect.inflate(bullet.rect.width + padding * 2, bullet.rect.height + padding * 2)
    start = (round(bullet.previous_pos.x), round(bullet.previous_pos.y))
    end = (round(bullet.pos.x), round(bullet.pos.y))
    return target.collidepoint(start) or target.collidepoint(end) or bool(target.clipline(start, end))


def bullet_hits(bullets, enemies):
    """Resolve each projectile against at most one live enemy."""
    hits = []
    for bullet in list(bullets):
        if not bullet.alive():
            continue
        for enemy in list(enemies):
            if not enemy.alive():
                continue
            if swept_bullet_hits_rect(bullet, enemy.rect, padding=3):
                bullet.kill()
                destroyed = enemy.take_damage(getattr(bullet, "damage", 1))
                hits.append((enemy, destroyed))
                if destroyed:
                    enemy.kill()
                break
    return hits
