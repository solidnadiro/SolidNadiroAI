"""Montaj STEP'i -> tek PNG: solda önden çapraz, sağda arkadan çapraz görünüş (denetçi ajanın baktığı resim).

Kullanım: onizle.py montaj.step cikti.png   (montaj STEP'inde yukarı yön +Y'dir)
"""
import sys

import cadquery as cq
import vtk


def main(step: str, png: str) -> None:
    ren = vtk.vtkRenderer()
    ren.SetBackground(1, 1, 1)
    for sh, _ad, loc, renk in cq.Assembly.importStep(step):
        m = vtk.vtkPolyDataMapper()
        m.SetInputData(sh.moved(loc).toVtkPolyData(0.15, 0.2, True))
        m.ScalarVisibilityOff()
        a = vtk.vtkActor()
        a.SetMapper(m)
        a.GetProperty().SetColor(*(renk.toTuple()[:3] if renk else (0.6, 0.6, 0.6)))
        a.GetProperty().SetAmbient(0.3)
        ren.AddActor(a)
    w = vtk.vtkRenderWindow()
    w.SetOffScreenRendering(1)
    w.SetSize(560, 520)
    w.SetMultiSamples(4)
    w.AddRenderer(ren)
    ek = vtk.vtkImageAppend()
    for yer in ((1.3, 0.9, 1.6), (-1.5, 0.7, -1.4)):
        c = ren.GetActiveCamera()
        c.SetFocalPoint(0, 0, 0)
        c.SetPosition(*yer)
        c.SetViewUp(0, 1, 0)
        ren.ResetCamera()
        c.Zoom(1.1)
        w.Render()
        f = vtk.vtkWindowToImageFilter()
        f.SetInput(w)
        f.ReadFrontBufferOff()
        f.Update()
        kopya = vtk.vtkImageData()
        kopya.DeepCopy(f.GetOutput())
        ek.AddInputData(kopya)
    ek.Update()
    p = vtk.vtkPNGWriter()
    p.SetFileName(png)
    p.SetInputData(ek.GetOutput())
    p.Write()


if __name__ == "__main__":
    main(*sys.argv[1:3])
