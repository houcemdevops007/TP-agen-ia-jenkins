# Jenkins du lab : la version LTS, deux plugins, et une configuration faite au démarrage (init.groovy.d)
FROM jenkins/jenkins:lts-jdk21
ENV JAVA_OPTS="-Djenkins.install.runSetupWizard=false"
RUN jenkins-plugin-cli --plugins workflow-aggregator matrix-auth
COPY init.groovy.d/ /usr/share/jenkins/ref/init.groovy.d/
COPY pipelines/ /opt/pipelines/
COPY --chmod=755 demo/ /opt/demo/
