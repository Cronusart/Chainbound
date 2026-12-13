using UnityEngine;

namespace SignalJam.UI.MenuNavigation
{
    // Angular impulse feeds two damped springs. The tip trails the root and
    // carries the last flick through release, even when the menu pauses time.
    internal sealed class BoundBookmarkMotion
    {
        private Vector2 previous, swing, velocity, tip, tipVelocity;
        private float phase;

        internal void Reset(Vector2 tilt)
        {
            previous = tilt;
            swing = velocity = tip = tipVelocity = Vector2.zero;
            phase = 0;
        }

        internal bool Step(Vector2 tilt, float dt, float strength)
        {
            if (dt <= 0) return false;
            Vector2 delta = tilt - previous;
            previous = tilt;
            if (strength <= 0 || dt > .2f)
            {
                bool dirty = swing != Vector2.zero || tip != Vector2.zero;
                Reset(tilt);
                return dirty;
            }
            if (delta.sqrMagnitude < .000001f && swing == Vector2.zero && tip == Vector2.zero &&
                velocity == Vector2.zero && tipVelocity == Vector2.zero) return false;

            // Clamp the impulse, not the input pose. Substeps keep low FPS stable.
            Vector2 drive = Vector2.ClampMagnitude(-delta / dt,480) * (.00165f * strength);
            int steps = Mathf.CeilToInt(dt * 120);
            float h = dt / steps;
            for (int i=0; i<steps; ++i)
            {
                velocity += ((drive - swing)*320 - velocity*21)*h;
                swing += velocity*h;
                tipVelocity += ((swing - tip)*190 - tipVelocity*13)*h;
                tip += tipVelocity*h;
            }
            phase += dt*13;
            if (swing.sqrMagnitude + tip.sqrMagnitude + velocity.sqrMagnitude +
                tipVelocity.sqrMagnitude < .00001f) Reset(tilt);
            return true;
        }

        internal Vector3 Bend(Vector3 p, float halfHeight, float pageWidth)
        {
            float length = -p.y - halfHeight;
            if (length <= 0) return p;
            float t = Mathf.Clamp01(length/18);
            float lane = p.x > Mathf.Floor(pageWidth/3)+10 ? .7f : 0;
            Vector2 a = Vector2.Lerp(swing,tip,Mathf.Clamp01(t+.15f+lane*.25f));
            a.x += .19f*(swing-tip).magnitude * Mathf.Sin(phase-4*t+lane);
            a = Vector2.ClampMagnitude(a,.88f);
            // Project the arc at constant root-to-vertex radius; no drift or
            // accumulating scale. UVs stay locked to the authored strips.
            float weight = Mathf.Sqrt(Mathf.Clamp01(length/10));
            a *= weight;
            p.x += length * a.x;
            p.z += length * a.y;
            p.y = -halfHeight - length * Mathf.Sqrt(1-a.sqrMagnitude);
            return p;
        }
    }
}
