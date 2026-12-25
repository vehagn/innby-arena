// The banquet's own surfaces: what glows, moves, shines or can be walked through. The rest of
// its textures have no need of a shader.

textures/banquet/sky
{
	surfaceparm sky
	surfaceparm noimpact
	surfaceparm nolightmap
	q3map_globaltexture
	q3map_lightsubdivide 768
	q3map_surfacelight 16
	q3map_lightRGB .45 .55 1
	q3map_sunExt .5 .62 1 38 215 48 2 12
	skyparms - 512 -
	{
		map textures/banquet/stars.png
		tcMod scale 3 3
		depthWrite
	}
}

textures/banquet/hallpaper
{
	qer_editorimage textures/banquet/wallpaper.png
	{
		map $lightmap
	}
	{
		map textures/banquet/wallpaper.png
		blendFunc filter
	}
	// What the mirror ball throws on it.
	{
		map textures/banquet/dots.png
		blendFunc add
		rgbGen const ( .42 .42 .42 )
		tcMod scale .5 .5
		tcMod scroll .035 .012
	}
}

textures/banquet/dance1
{
	surfaceparm nolightmap
	surfaceparm nomarks
	q3map_surfacelight 260
	q3map_lightRGB 1 .25 .6
	{
		map textures/banquet/dance1.png
		rgbGen const ( .8 .8 .8 )
	}
	{
		map textures/banquet/dance1.png
		blendFunc add
		rgbGen wave sin .5 .5 0 .45
	}
}

textures/banquet/dance2
{
	surfaceparm nolightmap
	surfaceparm nomarks
	q3map_surfacelight 260
	q3map_lightRGB 0.25 .7 1
	{
		map textures/banquet/dance2.png
		rgbGen const ( .8 .8 .8 )
	}
	{
		map textures/banquet/dance2.png
		blendFunc add
		rgbGen wave sin .5 .5 0.25 .45
	}
}

textures/banquet/dance3
{
	surfaceparm nolightmap
	surfaceparm nomarks
	q3map_surfacelight 260
	q3map_lightRGB 1 .7 .25
	{
		map textures/banquet/dance3.png
		rgbGen const ( .8 .8 .8 )
	}
	{
		map textures/banquet/dance3.png
		blendFunc add
		rgbGen wave sin .5 .5 0.5 .45
	}
}

textures/banquet/dance4
{
	surfaceparm nolightmap
	surfaceparm nomarks
	q3map_surfacelight 260
	q3map_lightRGB 0.6 .35 1
	{
		map textures/banquet/dance4.png
		rgbGen const ( .8 .8 .8 )
	}
	{
		map textures/banquet/dance4.png
		blendFunc add
		rgbGen wave sin .5 .5 0.75 .45
	}
}

textures/banquet/balloon1
{
	surfaceparm nonsolid
	surfaceparm trans
	surfaceparm noimpact
	surfaceparm nomarks
	{
		map $lightmap
	}
	{
		map $whiteimage
		blendFunc filter
		rgbGen const ( 1 .2 .28 )
	}
	{
		map $whiteimage
		blendFunc add
		rgbGen const ( 0.16 0.03 0.04 )
	}
	{
		map textures/banquet/shine.png
		blendFunc add
		tcGen environment
	}
}

textures/banquet/balloon2
{
	surfaceparm nonsolid
	surfaceparm trans
	surfaceparm noimpact
	surfaceparm nomarks
	{
		map $lightmap
	}
	{
		map $whiteimage
		blendFunc filter
		rgbGen const ( 0.2 .55 1 )
	}
	{
		map $whiteimage
		blendFunc add
		rgbGen const ( 0.03 0.09 0.16 )
	}
	{
		map textures/banquet/shine.png
		blendFunc add
		tcGen environment
	}
}

textures/banquet/balloon3
{
	surfaceparm nonsolid
	surfaceparm trans
	surfaceparm noimpact
	surfaceparm nomarks
	{
		map $lightmap
	}
	{
		map $whiteimage
		blendFunc filter
		rgbGen const ( 1 .78 .2 )
	}
	{
		map $whiteimage
		blendFunc add
		rgbGen const ( 0.16 0.12 0.03 )
	}
	{
		map textures/banquet/shine.png
		blendFunc add
		tcGen environment
	}
}

textures/banquet/balloon4
{
	surfaceparm nonsolid
	surfaceparm trans
	surfaceparm noimpact
	surfaceparm nomarks
	{
		map $lightmap
	}
	{
		map $whiteimage
		blendFunc filter
		rgbGen const ( 0.35 .85 .45 )
	}
	{
		map $whiteimage
		blendFunc add
		rgbGen const ( 0.06 0.14 0.07 )
	}
	{
		map textures/banquet/shine.png
		blendFunc add
		tcGen environment
	}
}

textures/banquet/string
{
	surfaceparm nonsolid
	surfaceparm nolightmap
	surfaceparm trans
	surfaceparm noimpact
	surfaceparm nomarks
	cull none
	{
		map $whiteimage
		rgbGen const ( .6 .58 .52 )
	}
}

textures/banquet/bow1
{
	surfaceparm nonsolid
	surfaceparm nomarks
	{
		map $lightmap
	}
	{
		map $whiteimage
		blendFunc filter
		rgbGen const ( .95 .78 .3 )
	}
}

textures/banquet/bow2
{
	surfaceparm nonsolid
	surfaceparm nomarks
	{
		map $lightmap
	}
	{
		map $whiteimage
		blendFunc filter
		rgbGen const ( .95 .95 .93 )
	}
}

textures/banquet/bow3
{
	surfaceparm nonsolid
	surfaceparm nomarks
	{
		map $lightmap
	}
	{
		map $whiteimage
		blendFunc filter
		rgbGen const ( .8 .17 .23 )
	}
}

textures/banquet/bow4
{
	surfaceparm nonsolid
	surfaceparm nomarks
	{
		map $lightmap
	}
	{
		map $whiteimage
		blendFunc filter
		rgbGen const ( .47 .2 .6 )
	}
}

textures/banquet/stool
{
	{
		map $lightmap
	}
	{
		map $whiteimage
		blendFunc filter
		rgbGen const ( .62 .12 .16 )
	}
}

textures/banquet/rail
{
	qer_editorimage textures/gothic_trim/wood2.jpg
	surfaceparm nonsolid
	surfaceparm nomarks
	cull none
	{
		map $lightmap
	}
	{
		map textures/gothic_trim/wood2.jpg
		blendFunc filter
	}
}

textures/banquet/brass
{
	surfaceparm nomarks
	cull none
	{
		map $lightmap
	}
	{
		map textures/banquet/brass.png
		blendFunc filter
	}
	{
		map textures/banquet/shine.png
		blendFunc add
		tcGen environment
		rgbGen const ( .35 .28 .16 )
	}
}

textures/banquet/mirrors
{
	surfaceparm nonsolid
	surfaceparm nolightmap
	surfaceparm nomarks
	{
		map textures/banquet/mirrors.png
		rgbGen const ( .75 .75 .8 )
	}
	{
		map textures/banquet/dots.png
		blendFunc add
		tcGen environment
	}
}

textures/banquet/flame
{
	surfaceparm nonsolid
	surfaceparm nolightmap
	surfaceparm noimpact
	surfaceparm nomarks
	surfaceparm trans
	cull none
	{
		map textures/banquet/flame.png
		blendFunc add
		rgbGen wave noise .9 .2 0 5
	}
}

textures/banquet/bunting
{
	surfaceparm nonsolid
	surfaceparm noimpact
	surfaceparm nomarks
	surfaceparm trans
	surfaceparm alphashadow
	cull none
	deformVertexes wave 64 sin 0 1.5 0 .25
	{
		map textures/banquet/bunting.png
		alphaFunc GE128
		depthWrite
		rgbGen const ( .8 .8 .8 )
	}
}

textures/banquet/banner
{
	surfaceparm nonsolid
	surfaceparm noimpact
	surfaceparm nomarks
	surfaceparm trans
	{
		map textures/banquet/banner.png
		alphaFunc GE128
		depthWrite
		rgbGen const ( .85 .85 .85 )
	}
}

textures/banquet/bulbs
{
	surfaceparm nonsolid
	surfaceparm nolightmap
	surfaceparm noimpact
	surfaceparm nomarks
	surfaceparm trans
	cull none
	{
		map textures/banquet/bulbs.png
		alphaFunc GE128
		depthWrite
	}
	{
		map textures/banquet/bulbs_glow.png
		blendFunc add
	}
}

textures/banquet/bulb
{
	surfaceparm nolightmap
	surfaceparm nomarks
	{
		map $whiteimage
		rgbGen const ( 1 .88 .62 )
	}
}

textures/banquet/window_out
{
	surfaceparm nolightmap
	q3map_surfacelight 220
	{
		map textures/banquet/window_out.png
		rgbGen const ( .95 .95 .95 )
	}
}

textures/banquet/bottles
{
	surfaceparm nolightmap
	q3map_surfacelight 60
	{
		map textures/banquet/bottles.png
		rgbGen const ( .8 .8 .8 )
	}
}

textures/banquet/pad
{
	surfaceparm nodamage
	surfaceparm nomarks
	{
		map $lightmap
	}
	{
		map textures/banquet/pad.png
		blendFunc filter
	}
	{
		map textures/banquet/pad_glow.png
		blendFunc add
		rgbGen wave sin .55 .45 0 1.4
	}
}

textures/banquet/water
{
	qer_editorimage textures/banquet/ripples.png
	surfaceparm nolightmap
	surfaceparm nomarks
	surfaceparm water
	surfaceparm nonsolid
	surfaceparm trans
	cull none
	{
		map $whiteimage
		blendFunc blend
		rgbGen const ( .05 .2 .3 )
		alphaGen const .6
	}
	{
		map textures/banquet/ripples.png
		blendFunc add
		rgbGen const ( .55 .55 .55 )
		tcMod scroll .03 .02
	}
	{
		map textures/banquet/ripples.png
		blendFunc add
		rgbGen const ( .35 .35 .35 )
		tcMod scale .6 .6
		tcMod scroll -.02 .03
	}
}

textures/banquet/water_still
{
	qer_editorimage textures/banquet/ripples.png
	surfaceparm nolightmap
	surfaceparm nomarks
	surfaceparm trans
	cull none
	{
		map $whiteimage
		blendFunc blend
		rgbGen const ( .05 .2 .3 )
		alphaGen const .6
	}
	{
		map textures/banquet/ripples.png
		blendFunc add
		rgbGen const ( .55 .55 .55 )
		tcMod scroll .03 .02
	}
	{
		map textures/banquet/ripples.png
		blendFunc add
		rgbGen const ( .35 .35 .35 )
		tcMod scale .6 .6
		tcMod scroll -.02 .03
	}
}

textures/banquet/wax
{
	qer_editorimage textures/banquet/linen.png
	surfaceparm nonsolid
	surfaceparm nomarks
	{
		map $lightmap
	}
	{
		map textures/banquet/linen.png
		blendFunc filter
	}
}
