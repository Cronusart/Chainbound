using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Chainbound.Combat
{
    /// <summary>
    /// Pooled world-space pixel particle bursts for the battle cinematics: one ParticleSystem per sheet (the same
    /// palette materials and 8 px sheets the move prefabs use), emitted by code so each burst can aim, converge or
    /// spread on the ground. Every particle keeps one random tile and fades out through the palette shader's
    /// ordered dither, so colours stay on the palette.
    /// </summary>
    public sealed class CombatCinematicParticles
    {
        private const float UnitsPerPixel = 5f / 64f;
        private const float WorldScale = 1.2f;
        private const float CellPixels = 8f;

        private readonly Transform _root;
        private readonly CombatCinematicsProfileSO _profile;
        private readonly Dictionary<string, ParticleSystem> _systems = new Dictionary<string, ParticleSystem>();

        public CombatCinematicParticles(Transform root, CombatCinematicsProfileSO profile)
        {
            _root = root;
            _profile = profile;
        }

        public static float CellWorldSize => CellPixels * UnitsPerPixel * WorldScale;

        /// <summary>Particles thrown from <paramref name="origin"/> inside a cone around <paramref name="direction"/>
        /// (a sphere when the direction is zero).</summary>
        public void Burst(string sheetTag, Vector3 origin, Vector3 direction, float coneDegrees, int count,
            float speedMin, float speedMax, float lifeMin, float lifeMax, float sizeScale = 1f)
        {
            ParticleSystem system = Resolve(sheetTag);
            if (system == null || count <= 0)
                return;

            bool aimed = direction.sqrMagnitude > 0.0001f;
            Vector3 axis = aimed ? direction.normalized : Vector3.up;
            var emit = new ParticleSystem.EmitParams { applyShapeToPosition = false };
            for (int i = 0; i < count; i++)
            {
                Vector3 dir = aimed ? RandomInCone(axis, coneDegrees) : Random.onUnitSphere;
                emit.position = origin + dir * Random.Range(0f, 0.25f);
                emit.velocity = dir * Random.Range(speedMin, speedMax);
                emit.startLifetime = Random.Range(lifeMin, lifeMax);
                emit.startSize = CellWorldSize * sizeScale;
                system.Emit(emit, 1);
            }
        }

        /// <summary>Particles spawned on a shell around <paramref name="center"/> that arrive at it as they die.</summary>
        public void Converge(string sheetTag, Vector3 center, int count, float radius, float seconds)
        {
            ParticleSystem system = Resolve(sheetTag);
            if (system == null || count <= 0)
                return;

            var emit = new ParticleSystem.EmitParams { applyShapeToPosition = false };
            for (int i = 0; i < count; i++)
            {
                Vector3 offset = Random.onUnitSphere * radius;
                offset.y = Mathf.Abs(offset.y) * 0.6f;
                float life = seconds * Random.Range(0.7f, 1f);
                emit.position = center + offset;
                emit.velocity = -offset / life;
                emit.startLifetime = life;
                emit.startSize = CellWorldSize;
                system.Emit(emit, 1);
            }
        }

        /// <summary>Particles rising off a disc around <paramref name="center"/>.</summary>
        public void Rise(string sheetTag, Vector3 center, int count, float radius, float speed, float life)
        {
            ParticleSystem system = Resolve(sheetTag);
            if (system == null || count <= 0)
                return;

            var emit = new ParticleSystem.EmitParams { applyShapeToPosition = false };
            for (int i = 0; i < count; i++)
            {
                Vector2 disc = Random.insideUnitCircle * radius;
                emit.position = center + new Vector3(disc.x, Random.Range(-0.3f, 0.6f), disc.y * 0.4f);
                emit.velocity = new Vector3(Random.Range(-0.3f, 0.3f), speed * Random.Range(0.7f, 1.2f), 0f);
                emit.startLifetime = life * Random.Range(0.75f, 1.1f);
                emit.startSize = CellWorldSize;
                system.Emit(emit, 1);
            }
        }

        /// <summary>Puffs spreading outward along the ground plane from <paramref name="center"/>.</summary>
        public void GroundRing(string sheetTag, Vector3 center, int count, float speed, float life)
        {
            ParticleSystem system = Resolve(sheetTag);
            if (system == null || count <= 0)
                return;

            var emit = new ParticleSystem.EmitParams { applyShapeToPosition = false };
            float step = Mathf.PI * 2f / count;
            for (int i = 0; i < count; i++)
            {
                float angle = i * step + Random.Range(-0.2f, 0.2f);
                var dir = new Vector3(Mathf.Cos(angle), 0f, Mathf.Sin(angle));
                emit.position = center + dir * 0.4f + Vector3.up * 0.2f;
                emit.velocity = dir * speed * Random.Range(0.7f, 1.15f) + Vector3.up * Random.Range(0.2f, 0.8f);
                emit.startLifetime = life * Random.Range(0.8f, 1.1f);
                emit.startSize = CellWorldSize * 1.2f;
                system.Emit(emit, 1);
            }
        }

        public void Clear()
        {
            foreach (ParticleSystem system in _systems.Values)
            {
                if (system != null)
                    system.Clear(true);
            }
        }

        public void Dispose()
        {
            foreach (ParticleSystem system in _systems.Values)
            {
                if (system != null)
                    Object.Destroy(system.gameObject);
            }

            _systems.Clear();
        }

        private ParticleSystem Resolve(string sheetTag)
        {
            if (string.IsNullOrEmpty(sheetTag))
                return null;
            if (_systems.TryGetValue(sheetTag, out ParticleSystem existing) && existing != null)
                return existing;

            CombatCinematicsProfileSO.ParticleSheet sheet = _profile != null ? _profile.FindSheet(sheetTag) : null;
            if (sheet == null && !string.Equals(sheetTag, "sparks"))
                sheet = _profile != null ? _profile.FindSheet("sparks") : null;
            if (sheet == null || _root == null)
                return null;

            var go = new GameObject("CinematicParticles_" + sheetTag);
            go.transform.SetParent(_root, false);
            var system = go.AddComponent<ParticleSystem>();
            system.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);

            ParticleSystem.MainModule main = system.main;
            main.loop = false;
            main.playOnAwake = false;
            main.duration = 1f;
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            main.gravityModifier = sheet.gravity;
            main.startColor = Color.white;
            main.startSize = CellWorldSize;
            main.maxParticles = 256;
            main.scalingMode = ParticleSystemScalingMode.Hierarchy;

            ParticleSystem.EmissionModule emission = system.emission;
            emission.enabled = false;
            ParticleSystem.ShapeModule shape = system.shape;
            shape.enabled = false;

            if (sheet.drag > 0f)
            {
                ParticleSystem.LimitVelocityOverLifetimeModule limit = system.limitVelocityOverLifetime;
                limit.enabled = true;
                limit.limit = 0.5f;
                limit.dampen = sheet.drag;
            }

            // Stepped alpha: the palette shader turns it into an ordered dither, so particles fade on palette.
            ParticleSystem.ColorOverLifetimeModule colour = system.colorOverLifetime;
            colour.enabled = true;
            var gradient = new Gradient { mode = GradientMode.Fixed };
            gradient.SetKeys(
                new[] { new GradientColorKey(Color.white, 0f), new GradientColorKey(Color.white, 1f) },
                new[]
                {
                    new GradientAlphaKey(1f, 0.6f), new GradientAlphaKey(0.66f, 0.76f),
                    new GradientAlphaKey(0.33f, 0.9f), new GradientAlphaKey(0f, 1f),
                });
            colour.color = new ParticleSystem.MinMaxGradient(gradient);

            ParticleSystem.TextureSheetAnimationModule tiles = system.textureSheetAnimation;
            tiles.enabled = true;
            tiles.mode = ParticleSystemAnimationMode.Grid;
            tiles.numTilesX = Mathf.Max(1, sheet.tiles);
            tiles.numTilesY = 1;
            tiles.animation = ParticleSystemAnimationType.WholeSheet;
            tiles.frameOverTime = new ParticleSystem.MinMaxCurve(0f, 0.999f);
            tiles.startFrame = 0f;

            var renderer = go.GetComponent<ParticleSystemRenderer>();
            renderer.renderMode = ParticleSystemRenderMode.Billboard;
            renderer.alignment = ParticleSystemRenderSpace.View;
            renderer.sharedMaterial = sheet.material;
            renderer.shadowCastingMode = ShadowCastingMode.Off;
            renderer.receiveShadows = false;
            renderer.lightProbeUsage = LightProbeUsage.Off;
            renderer.reflectionProbeUsage = ReflectionProbeUsage.Off;
            renderer.minParticleSize = 0f;
            renderer.maxParticleSize = 1f;
            renderer.sortingFudge = -2f;

            system.Play(true);
            _systems[sheetTag] = system;
            return system;
        }

        private static Vector3 RandomInCone(Vector3 axis, float coneDegrees)
        {
            float angle = Random.Range(0f, coneDegrees * 0.5f) * Mathf.Deg2Rad;
            float spin = Random.Range(0f, Mathf.PI * 2f);
            Vector3 perpendicular = Vector3.Cross(axis, Mathf.Abs(axis.y) < 0.95f ? Vector3.up : Vector3.right).normalized;
            Vector3 other = Vector3.Cross(axis, perpendicular);
            Vector3 radial = perpendicular * Mathf.Cos(spin) + other * Mathf.Sin(spin);
            return (axis * Mathf.Cos(angle) + radial * Mathf.Sin(angle)).normalized;
        }
    }
}
