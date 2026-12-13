using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.RenderGraphModule;
using UnityEngine.Rendering.Universal;

namespace Chainbound.Combat
{
    /// <summary>
    /// One full-screen procedural triangle drawn before post-processing (so bloom and the grade apply on top):
    /// pixel focus lines around a focus point, a dithered flash, a dithered type-tinted vignette and signal-tear
    /// bands, all in <c>Hidden/Chainbound/CombatScreenFx</c>. No colour-buffer copy. Enqueued only while one of
    /// the effects is active.
    /// </summary>
    public sealed class CombatScreenFxPass : ScriptableRenderPass
    {
        private readonly Material _material;
        private readonly MaterialPropertyBlock _properties = new MaterialPropertyBlock();

        private sealed class PassData
        {
            public Material material;
            public MaterialPropertyBlock properties;
        }

        public CombatScreenFxPass(Material material)
        {
            _material = material;
            renderPassEvent = RenderPassEvent.BeforeRenderingPostProcessing;
            profilingSampler = new ProfilingSampler("Combat Screen FX");
        }

        public MaterialPropertyBlock Properties => _properties;

        public override void RecordRenderGraph(RenderGraph renderGraph, ContextContainer frameData)
        {
            if (_material == null)
                return;

            var resources = frameData.Get<UniversalResourceData>();
            using (IRasterRenderGraphBuilder builder =
                   renderGraph.AddRasterRenderPass<PassData>("Combat Screen FX", out PassData data, profilingSampler))
            {
                data.material = _material;
                data.properties = _properties;
                // ReadWrite: the pass alpha-blends over what is already there, so the attachment must be loaded.
                builder.SetRenderAttachment(resources.activeColorTexture, 0, AccessFlags.ReadWrite);
                builder.AllowPassCulling(false);
                builder.SetRenderFunc(static (PassData d, RasterGraphContext context) =>
                {
                    context.cmd.DrawProcedural(Matrix4x4.identity, d.material, 0, MeshTopology.Triangles, 3, 1, d.properties);
                });
            }
        }
    }
}
