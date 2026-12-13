using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.RenderGraphModule;
using UnityEngine.Rendering.Universal;

namespace Chainbound.Combat
{
    /// <summary>
    /// One raster pass, no colour-buffer copy: a full-screen triangle multiplies the camera colour
    /// (Blend DstColor Zero) toward the dim colour, then the kept layers (Chainlings) are redrawn at
    /// their own depth so they stay undimmed. Transparents (move VFX, walls, popups) render after it.
    /// Cost: one full-screen blend plus a redraw of the few kept renderers.
    /// </summary>
    public sealed class CombatBackgroundDimPass : ScriptableRenderPass
    {
        private static readonly int DimColorId = Shader.PropertyToID("_DimColor");

        // Same order URP's forward opaque pass uses, so multi-pass sprites (outline + body) redraw identically.
        private static readonly List<ShaderTagId> KeepShaderTags = new List<ShaderTagId>
        {
            new ShaderTagId("SRPDefaultUnlit"),
            new ShaderTagId("UniversalForward"),
            new ShaderTagId("UniversalForwardOnly"),
        };

        private readonly Material _material;
        private readonly MaterialPropertyBlock _properties = new MaterialPropertyBlock();
        private LayerMask _keepLayers;
        private Color _multiplier = Color.white;

        private sealed class PassData
        {
            public Material material;
            public MaterialPropertyBlock properties;
            public RendererListHandle keep;
            public bool hasKeep;
        }

        public CombatBackgroundDimPass(Material material)
        {
            _material = material;
            renderPassEvent = RenderPassEvent.AfterRenderingSkybox;
            profilingSampler = new ProfilingSampler("Combat Background Dim");
        }

        public void Configure(Color multiplier, LayerMask keepLayers, RenderPassEvent passEvent)
        {
            _multiplier = multiplier;
            _keepLayers = keepLayers;
            renderPassEvent = passEvent;
        }

        public override void RecordRenderGraph(RenderGraph renderGraph, ContextContainer frameData)
        {
            if (_material == null)
                return;

            var resources = frameData.Get<UniversalResourceData>();
            var cameraData = frameData.Get<UniversalCameraData>();
            var renderingData = frameData.Get<UniversalRenderingData>();
            var lightData = frameData.Get<UniversalLightData>();

            using (IRasterRenderGraphBuilder builder =
                   renderGraph.AddRasterRenderPass<PassData>("Combat Background Dim", out PassData data, profilingSampler))
            {
                _properties.SetColor(DimColorId, _multiplier);
                data.material = _material;
                data.properties = _properties;
                data.hasKeep = _keepLayers.value != 0;
                if (data.hasKeep)
                {
                    DrawingSettings drawing = RenderingUtils.CreateDrawingSettings(
                        KeepShaderTags, renderingData, cameraData, lightData, SortingCriteria.CommonOpaque);
                    var filtering = new FilteringSettings(RenderQueueRange.opaque, _keepLayers);
                    var listParams = new RendererListParams(renderingData.cullResults, drawing, filtering);
                    data.keep = renderGraph.CreateRendererList(listParams);
                    builder.UseRendererList(data.keep);
                }

                // ReadWrite: Blend DstColor reads the attachment, so it must be loaded (tile GPUs).
                builder.SetRenderAttachment(resources.activeColorTexture, 0, AccessFlags.ReadWrite);
                builder.SetRenderAttachmentDepth(resources.activeDepthTexture, AccessFlags.ReadWrite);
                builder.AllowPassCulling(false);
                builder.SetRenderFunc(static (PassData d, RasterGraphContext context) =>
                {
                    context.cmd.DrawProcedural(Matrix4x4.identity, d.material, 0, MeshTopology.Triangles, 3, 1, d.properties);
                    if (d.hasKeep)
                        context.cmd.DrawRendererList(d.keep);
                });
            }
        }
    }
}
