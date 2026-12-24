// In front of d3d12_win.c: MinGW's d3d12.h gives these functions their result back, Microsoft's writes it to a pointer.
#include <windows.h>
#include <d3d12.h>
#undef ID3D12DescriptorHeap_GetCPUDescriptorHandleForHeapStart
#define ID3D12DescriptorHeap_GetCPUDescriptorHandleForHeapStart(This, out) ((This)->lpVtbl->GetCPUDescriptorHandleForHeapStart((This), (out)))
#undef ID3D12DescriptorHeap_GetGPUDescriptorHandleForHeapStart
#define ID3D12DescriptorHeap_GetGPUDescriptorHandleForHeapStart(This, out) ((This)->lpVtbl->GetGPUDescriptorHandleForHeapStart((This), (out)))
