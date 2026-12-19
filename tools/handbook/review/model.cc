// SPDX-License-Identifier: MIT
// Converts the surface groups exported by build.py using Asymptote's PRC writer.
#include <prc/oPRCFile.h>
#include <memory>
#include <fstream>
#include <iostream>
#include <string>

using namespace prc;

int main(int argc, char **argv) {
    if (argc != 4) return 1;
    std::ios::sync_with_stdio(false);
    std::vector<unsigned char> labels[2];
    for (int i = 0; i != 2; ++i) {
        std::ifstream src(argv[i+2], std::ios::binary);
        labels[i].assign(std::istreambuf_iterator<char>(src), {});
        if (labels[i].empty()) return 6;
    }
    oPRCFile file(argv[1]);
    std::string name;
    double r, g, b;
    uint32_t n, m;
    file.begingroup("BETTY BTY-12");
    while (std::cin >> name >> r >> g >> b >> n >> m) {
        if (n > 1000000 || m > 2000000 || m == 0) return 2;
        std::unique_ptr<double[][3]> vertices(new double[n][3]);
        std::unique_ptr<uint32_t[][3]> faces(new uint32_t[m][3]);
        for (uint32_t i = 0; i < n; i++)
            for (auto &v : vertices[i]) if (!(std::cin >> v)) return 3;
        for (uint32_t i = 0; i < m; i++)
            for (auto &v : faces[i]) if (!(std::cin >> v) || v >= n) return 4;
        file.begingroup(name.c_str());
        PRCmaterial finish(RGBAColour(r*.4, g*.4, b*.4), RGBAColour(r, g, b),
            RGBAColour(.18*r, .18*g, .18*b), RGBAColour(.12, .12, .12), 1, 16);
        const bool panel = name == "front" || name == "rear";
        std::unique_ptr<double[][2]> uv;
        if (panel) {
            const bool back = name == "rear";
            uv.reset(new double[n][2]);
            for (uint32_t j = 0; j < n; j++) {
                uv[j][0] = .5 + (back ? -1 : 1)*vertices[j][0]/232;
                uv[j][1] = .5 + vertices[j][1]/74;
            }
            finish.picture_format = KEPRCPicture_PNG;
            finish.picture_replace = true;
            finish.picture_data = labels[back].data();
            finish.picture_size = labels[back].size();
        }
        file.addTriangles<double[3]>(n, vertices.get(), m, faces.get(), finish,
             0, nullptr, nullptr, panel ? n : 0, uv.get(), panel ? faces.get() : nullptr,
             0, nullptr, nullptr, 0, nullptr, nullptr, 25);
        file.endgroup();
    }
    file.endgroup();
    return file.finish() ? 0 : 5;
}
