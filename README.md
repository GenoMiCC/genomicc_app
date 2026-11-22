# GenoMiCC App

## GitLab CI

Push a Git tag such as `v0.1.0` to build and publish the image to the project's GitLab Container Registry as `v0.1.0` and `latest`. The [pipeline](.gitlab-ci.yml) requires an enabled registry and a runner that supports rootless BuildKit.

[App documentation](app/README.md)
